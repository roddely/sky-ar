# Bầu trời AR

Ứng dụng web nhận diện chòm sao qua camera điện thoại theo thời gian thực.

- Vị trí: GPS độ chính xác cao (`enableHighAccuracy`, không dùng vị trí cũ), cập nhật liên tục.
- Thời gian: giờ sidereal và vị trí sao tính lại mỗi khung hình; hành tinh và Mặt Trăng mỗi giây.
- Dữ liệu: 2.309 sao (cấp ≤ 5,3) và đường nối 88 chòm sao từ d3-celestial (BSD-3), có hiệu chỉnh tuế sai và khúc xạ khí quyển.
- Hướng: la bàn + con quay hồi chuyển (DeviceOrientation), có thể bù hướng và góc nhìn trong Cài đặt.

Mở bằng Safari (HTTPS) và cho phép Camera, Vị trí, Chuyển động & hướng.

Tài liệu kỹ thuật chi tiết: [TECHNICAL.md](TECHNICAL.md)

Dữ liệu sao © 2015 Olaf Frohn, [d3-celestial](https://github.com/ofrohn/d3-celestial) (BSD-3-Clause), nguồn gốc từ danh mục Hipparcos.
