# -*- coding: utf-8 -*-
"""
Module đọc và tiền xử lý dữ liệu Human vs Bot.

Hỗ trợ tự động tìm file .csv hoặc .xlsx trong thư mục dự án,
phân tích EDA cơ bản, mã hóa đặc trưng phân loại và chuẩn bị dữ liệu cho huấn luyện.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OrdinalEncoder, StandardScaler

# Cột nhãn trong dataset (0: Human, 1: Bot — theo quy ước phổ biến)
TARGET_COLUMN = "target"

# Cột văn bản địa lý — giữ riêng để mã hóa thứ tự (OrdinalEncoder)
CITY_COLUMN = "city"


def get_project_root() -> Path:
    """Trả về thư mục chứa module này (gốc project)."""
    return Path(__file__).resolve().parent


def discover_dataset_path(
    root: Optional[Union[str, Path]] = None,
) -> Path:
    """
    Tìm file dữ liệu .csv hoặc .xlsx trong thư mục gốc hoặc thư mục con (ưu tiên thư mục Dataset).

    Parameters
    ----------
    root : đường dẫn gốc; mặc định là thư mục chứa data_loader.py

    Returns
    -------
    Path đến file dữ liệu đầu tiên tìm được

    Raises
    ------
    FileNotFoundError nếu không tìm thấy file phù hợp
    """
    base = Path(root) if root is not None else get_project_root()
    search_roots = [base, base / "Dataset", base / "data", base / "datasets"]

    extensions = ("*.csv", "*.xlsx", "*.xls")
    candidates: List[Path] = []
    for sr in search_roots:
        if not sr.is_dir():
            continue
        for ext in extensions:
            candidates.extend(sorted(sr.rglob(ext)))

    # Bỏ qua file tạm / cache phổ biến
    def ok(p: Path) -> bool:
        name = p.name.lower()
        return not name.startswith("~$") and "$" not in name

    candidates = [p for p in candidates if ok(p)]
    if not candidates:
        raise FileNotFoundError(
            f"Không tìm thấy file .csv/.xlsx trong: {base} "
            "(hãy đặt dataset vào thư mục Dataset/ hoặc chỉ định đường dẫn thủ công)."
        )
    return candidates[0]


def load_raw_dataframe(path: Union[str, Path]) -> pd.DataFrame:
    """
    Đọc file CSV hoặc Excel vào DataFrame.

    Parameters
    ----------
    path : đường dẫn tới file .csv, .xlsx hoặc .xls
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file: {path}")

    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path)
    if suffix in (".xlsx", ".xls"):
        return pd.read_excel(path)
    raise ValueError(f"Định dạng không được hỗ trợ: {suffix}")


def eda_basic_report(df: pd.DataFrame, target_col: str = TARGET_COLUMN) -> Dict[str, Any]:
    """
    Phân tích khám phá dữ liệu (EDA) cơ bản.

    Trả về dictionary gồm: kích thước, số giá trị thiếu theo cột,
    phân bố nhãn (Human/Bot nếu target là 0/1).
    """
    report: Dict[str, Any] = {
        "so_dong": int(df.shape[0]),
        "so_cot": int(df.shape[1]),
        "tong_gia_tri_thieu": int(df.isna().sum().sum()),
        "gia_tri_thieu_theo_cot": df.isna().sum().to_dict(),
    }

    if target_col in df.columns:
        vc = df[target_col].value_counts().sort_index()
        report["phan_bo_nhan"] = vc.to_dict()
        report["ty_le_nhan"] = (vc / len(df)).to_dict()

    return report


def _replace_unknown_with_nan(series: pd.Series) -> pd.Series:
    """Chuỗi 'Unknown' (không phân biệt hoa thường) được coi là thiếu."""
    s = series.copy()
    if s.dtype == object:
        mask = s.astype(str).str.strip().str.lower() == "unknown"
        s = s.where(~mask, np.nan)
    return s


def _clean_feature_frame(X: pd.DataFrame) -> pd.DataFrame:
    """
    Xử lý từng cột đặc trưng:
    - Cột không phải city: chuyển chuỗi số sang float, Unknown -> NaN.
    - Cột city: giữ dạng text, Unknown -> NaN (sau đó OrdinalEncoder xử lý).
    """
    X = X.copy()
    for col in X.columns:
        if col == CITY_COLUMN:
            X[col] = _replace_unknown_with_nan(X[col])
            continue
        if X[col].dtype == object:
            X[col] = _replace_unknown_with_nan(X[col])
            X[col] = pd.to_numeric(X[col], errors="coerce")
    return X


def _impute_numeric_median(
    X: pd.DataFrame, medians: Optional[Dict[str, float]] = None
) -> Tuple[pd.DataFrame, Dict[str, float]]:
    """
    Điền giá trị thiếu ở cột số bằng trung vị.

    Nếu `medians` là None: tính median trên chính `X` và trả về dict (dùng khi fit trên train).
    Nếu đã có `medians`: áp dụng median đã học (dùng cho test / predict).
    """
    X = X.copy()
    num_cols = X.select_dtypes(include=[np.number]).columns
    learned: Dict[str, float] = {}

    for c in num_cols:
        if medians is not None and c in medians:
            med = medians[c]
        else:
            med = float(X[c].median()) if len(X) else 0.0
            if pd.isna(med):
                med = 0.0
            learned[c] = med
        X[c] = X[c].fillna(med)

    if medians is None:
        return X, learned
    return X, medians


class FeaturePreprocessor:
    """
    Lưu trạng thái OrdinalEncoder (city) và StandardScaler để
    áp dụng cùng một biến đổi cho tập kiểm tra hoặc mẫu dự đoán mới.
    """

    def __init__(self) -> None:
        self.city_encoder: Optional[OrdinalEncoder] = None
        self.scaler: Optional[StandardScaler] = None
        self.feature_columns_: Optional[List[str]] = None
        self.city_was_present_: bool = False
        # Median của từng cột số — chỉ học trên tập train để tránh rò rỉ nhãn test
        self.numeric_medians_: Dict[str, float] = {}

    def fit(self, X: pd.DataFrame) -> "FeaturePreprocessor":
        """Học median (số), mã hóa city và scaler trên tập huấn luyện."""
        self.feature_columns_ = list(X.columns)
        self.city_was_present_ = CITY_COLUMN in X.columns

        Xp = X.copy()
        Xp = _clean_feature_frame(Xp)
        Xp, learned_medians = _impute_numeric_median(Xp, medians=None)
        self.numeric_medians_ = learned_medians

        if self.city_was_present_:
            # Điền city thiếu bằng chuỗi đặc biệt để OrdinalEncoder có một lớp ổn định
            fill_city = Xp[CITY_COLUMN].fillna("__MISSING__").astype(str)
            self.city_encoder = OrdinalEncoder(
                handle_unknown="use_encoded_value",
                unknown_value=-1,
                encoded_missing_value=-1,
            )
            self.city_encoder.fit(fill_city.values.reshape(-1, 1))
            enc = self.city_encoder.transform(fill_city.values.reshape(-1, 1)).ravel()
            Xp = Xp.drop(columns=[CITY_COLUMN])
            Xp.insert(0, "city_encoded", enc)

        self.scaler = StandardScaler()
        self.scaler.fit(Xp.values.astype(np.float64))
        return self

    def transform(self, X: pd.DataFrame) -> np.ndarray:
        """Áp dụng mã hóa + chuẩn hóa; trả về numpy array."""
        if self.feature_columns_ is None or self.scaler is None:
            raise RuntimeError("Gọi fit() trước khi transform().")

        Xp = X.reindex(columns=self.feature_columns_, copy=True)
        Xp = _clean_feature_frame(Xp)
        Xp, _ = _impute_numeric_median(Xp, medians=self.numeric_medians_)

        if self.city_was_present_:
            assert self.city_encoder is not None
            fill_city = Xp[CITY_COLUMN].fillna("__MISSING__").astype(str)
            enc = self.city_encoder.transform(
                fill_city.values.reshape(-1, 1)
            ).ravel()
            Xp = Xp.drop(columns=[CITY_COLUMN])
            Xp.insert(0, "city_encoded", enc)

        return self.scaler.transform(Xp.values.astype(np.float64))

    def get_feature_names_after_transform(self) -> List[str]:
        """Tên cột sau khi thay city bằng city_encoded (phục vụ hiển thị / debug)."""
        if self.feature_columns_ is None:
            return []
        names = list(self.feature_columns_)
        if self.city_was_present_ and CITY_COLUMN in names:
            i = names.index(CITY_COLUMN)
            names[i] = "city_encoded"
        return names


def prepare_features_and_target(
    df: pd.DataFrame,
    target_col: str = TARGET_COLUMN,
) -> Tuple[pd.DataFrame, pd.Series]:
    """
    Tách X, y — chỉ làm sạch nhẹ (Unknown -> NaN, ép số); chưa điền median / scale
    (để tránh rò rỉ khi sau đó chia train/test).

    Dùng khi cần DataFrame đặc trưng thô trước khi pipeline huấn luyện.
    """
    if target_col not in df.columns:
        raise KeyError(f"Thiếu cột nhãn: {target_col}")

    y = df[target_col].astype(int).copy()
    X = df.drop(columns=[target_col]).copy()
    X = _clean_feature_frame(X)
    return X, y


def train_val_split_scaled(
    df: pd.DataFrame,
    target_col: str = TARGET_COLUMN,
    test_size: float = 0.2,
    random_state: int = 42,
    stratify: bool = True,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, FeaturePreprocessor]:
    """
    Chia train/test (mặc định 80/20), fit preprocessor chỉ trên tập train
    (median số, OrdinalEncoder city, StandardScaler), rỗi transform cả hai tập.

    Returns
    -------
    X_train, X_test, y_train, y_test, preprocessor
    """
    X, y = prepare_features_and_target(df, target_col=target_col)

    strat = y if stratify and y.nunique() > 1 else None
    X_train_df, X_test_df, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=random_state,
        stratify=strat,
    )

    pre = FeaturePreprocessor()
    pre.fit(X_train_df)

    X_train = pre.transform(X_train_df)
    X_test = pre.transform(X_test_df)

    return X_train, X_test, y_train.values, y_test.values, pre


def default_single_row_from_preprocessor(
    preprocessor: FeaturePreprocessor,
) -> pd.DataFrame:
    """
    Tạo một dòng đặc trưng mặc định (median đã học + city='Unknown') để điền form Predict.
    """
    if preprocessor.feature_columns_ is None:
        raise RuntimeError("Preprocessor chưa được fit.")

    row: Dict[str, Any] = {}
    for c in preprocessor.feature_columns_:
        if c == CITY_COLUMN:
            row[c] = "Unknown"
        elif c in preprocessor.numeric_medians_:
            row[c] = preprocessor.numeric_medians_[c]
        else:
            row[c] = 0.0
    return pd.DataFrame([row])


def label_int_to_name(y: Union[int, np.ndarray]) -> Union[str, List[str]]:
    """Chuyển nhãn số 0/1 sang tên hiển thị (có thể chỉnh nếu dataset đảo ngược)."""
    mapping = {0: "Human", 1: "Bot"}

    if isinstance(y, (int, np.integer)):
        return mapping.get(int(y), str(y))

    out: List[str] = []
    for v in np.asarray(y).ravel():
        out.append(mapping.get(int(v), str(v)))
    return out


__all__ = [
    "TARGET_COLUMN",
    "CITY_COLUMN",
    "get_project_root",
    "discover_dataset_path",
    "load_raw_dataframe",
    "eda_basic_report",
    "prepare_features_and_target",
    "train_val_split_scaled",
    "FeaturePreprocessor",
    "default_single_row_from_preprocessor",
    "label_int_to_name",
]
