# -*- coding: utf-8 -*-
"""
Tên đặc trưng (feature) hiển thị tiếng Việt dễ đọc — map từ tên cột trong CSV gốc.
"""

from __future__ import annotations

from typing import Dict

# Khóa = tên cột trong dataset; giá trị = nhãn hiển thị (tiếng Việt)
FEATURE_LABELS_VI: Dict[str, str] = {
    "has_domain": "Có tên miền (domain)",
    "has_birth_date": "Có ngày sinh",
    "has_photo": "Có ảnh đại diện",
    "can_post_on_wall": "Có thể đăng lên tường",
    "can_send_message": "Có thể gửi tin nhắn",
    "has_website": "Có website",
    "gender": "Giới tính (mã hóa)",
    "has_short_name": "Có tên ngắn",
    "has_first_name": "Có tên",
    "has_last_name": "Có họ",
    "access_to_closed_profile": "Truy cập profile kín",
    "is_profile_closed": "Profile đang khóa/kín",
    "has_nickname": "Có biệt danh",
    "has_maiden_name": "Có tên thời con gái",
    "has_mobile": "Có số điện thoại",
    "all_posts_visible": "Mọi bài đăng hiển thị",
    "audio_available": "Có audio",
    "has_interests": "Có sở thích",
    "has_books": "Có sách yêu thích",
    "has_tv": "Có chương trình TV",
    "has_quotes": "Có trích dẫn",
    "has_about": "Có phần giới thiệu (about)",
    "has_games": "Có game",
    "has_movies": "Có phim",
    "has_activities": "Có hoạt động",
    "has_music": "Có nhạc",
    "can_add_as_friend": "Cho phép thêm bạn",
    "can_invite_to_group": "Có thể mời vào nhóm",
    "subscribers_count": "Số người theo dõi (subscribers)",
    "is_blacklisted": "Bị chặn/blacklist",
    "has_career": "Có thông tin nghề nghiệp",
    "has_military_service": "Có thông tin quân ngũ",
    "has_hometown": "Có quê quán",
    "marital_status": "Tình trạng hôn nhân",
    "has_universities": "Có trường đại học",
    "has_schools": "Có trường phổ thông",
    "has_relatives": "Có người thân liên kết",
    "is_verified": "Tài khoản đã xác minh",
    "is_confirmed": "Tài khoản đã xác nhận",
    "has_status": "Có trạng thái (status)",
    "posts_count": "Số lượng bài đăng",
    "avg_likes": "Lượt thích trung bình / bài",
    "links_ratio": "Tỷ lệ liên kết trong bài",
    "hashtags_ratio": "Tỷ lệ hashtag",
    "avg_keywords": "Độ dài từ khóa trung bình",
    "avg_text_length": "Độ dài văn bản trung bình",
    "attachments_ratio": "Tỷ lệ đính kèm",
    "avg_comments": "Bình luận trung bình / bài",
    "reposts_ratio": "Tỷ lệ chia sẻ lại",
    "ads_ratio": "Tỷ lệ quảng cáo",
    "avg_views": "Lượt xem trung bình",
    "posting_frequency_days": "Tần suất đăng (ngày)",
    "phone_numbers_ratio": "Tỷ lệ số điện thoại trong nội dung",
    "avg_text_uniqueness": "Độ độc đáo văn bản trung bình",
    "city": "Thành phố / khu vực",
    "has_occupation": "Có nghề nghiệp",
    "occupation_type_university": "Loại nghề: trường đại học",
    "occupation_type_work": "Loại nghề: công việc",
    "has_personal_data": "Có dữ liệu cá nhân bổ sung",
}


def feature_label_vi(key: str) -> str:
    """Trả về nhãn tiếng Việt; nếu không có trong map thì trả về tên gốc."""
    if not key:
        return ""
    return FEATURE_LABELS_VI.get(str(key), str(key))


__all__ = ["FEATURE_LABELS_VI", "feature_label_vi"]
