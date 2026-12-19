# Bầu trời AR — Tài liệu kỹ thuật

Ứng dụng web chạy trên điện thoại. Nó mở camera sau và dùng GPS, la bàn, con quay hồi chuyển để xác định camera đang hướng về đâu trên bầu trời. Sau đó nó vẽ lên hình camera các ngôi sao, đường nối chòm sao, tên chòm sao, hành tinh và Mặt Trăng, cập nhật theo thời gian thực.

- **Địa chỉ:** https://roddely.github.io/sky-ar/
- **Mã nguồn:** một file duy nhất `index.html`, gồm HTML, CSS, JavaScript và dữ liệu sao nhúng sẵn. Không có bước build, không có thư viện ngoài, không có server.
- **Thiết bị mục tiêu:** iPhone (Safari, iOS 13 trở lên). Có thể chạy trên Android Chrome.

---

## Mục lục

1. [Tổng quan kiến trúc](#1-tổng-quan-kiến-trúc)
2. [Cấu trúc thư mục](#2-cấu-trúc-thư-mục)
3. [Luồng khởi động và quyền truy cập](#3-luồng-khởi-động-và-quyền-truy-cập)
4. [Định vị GPS](#4-định-vị-gps)
5. [Tính toán thiên văn](#5-tính-toán-thiên-văn)
6. [Hướng của điện thoại](#6-hướng-của-điện-thoại)
7. [Phép chiếu lên màn hình](#7-phép-chiếu-lên-màn-hình)
8. [Vẽ và giao diện](#8-vẽ-và-giao-diện)
9. [Cài đặt người dùng](#9-cài-đặt-người-dùng)
10. [Dữ liệu và tài nguyên sử dụng](#10-dữ-liệu-và-tài-nguyên-sử-dụng)
11. [Độ chính xác và kiểm chứng](#11-độ-chính-xác-và-kiểm-chứng)
12. [Triển khai](#12-triển-khai)
13. [Giới hạn đã biết](#13-giới-hạn-đã-biết)
14. [Hướng dẫn bảo trì](#14-hướng-dẫn-bảo-trì)

---

## 1. Tổng quan kiến trúc

```
 ┌──────────┐   ┌──────────────┐   ┌───────────────┐
 │  GPS     │   │ Đồng hồ máy  │   │ La bàn + con  │
 │ (vĩ/kinh)│   │ (UTC, ms)    │   │ quay (α β γ)  │
 └────┬─────┘   └──────┬───────┘   └──────┬────────┘
      │                │                  │
      ▼                ▼                  ▼
 ┌──────────────────────────────┐   ┌─────────────────────┐
 │ Ma trận Xích đạo J2000 → ENU │   │ Quaternion tư thế   │
 │ (tuế sai + giờ sao địa phương)│   │ camera → ENU        │
 └──────────────┬───────────────┘   └──────────┬──────────┘
                │   mỗi khung hình (~60 lần/s)  │
                ▼                               ▼
          ┌────────────────────────────────────────┐
          │ Chiếu phối cảnh lên màn hình (pinhole)  │
          └───────────────────┬────────────────────┘
                              ▼
       <video> camera (nền)  +  <canvas> lớp phủ (sao, đường, tên)
```

Mọi phép tính chạy trên trình duyệt của điện thoại. Ứng dụng không gửi dữ liệu nào ra ngoài.

**Hệ tọa độ dùng trong code:**

| Ký hiệu | Hệ | Trục |
|---|---|---|
| J2000 | Xích đạo, kỷ nguyên J2000.0 | x → điểm xuân phân, z → cực Bắc thiên cầu |
| Of-date | Xích đạo của ngày hiện tại | như trên, sau khi hiệu chỉnh tuế sai |
| ENU | Chân trời địa phương | x = Đông, y = Bắc, z = Thiên đỉnh |
| Thiết bị | Theo chuẩn W3C | x sang phải màn hình, y lên trên, z hướng ra khỏi màn hình (camera sau nhìn theo −z) |

---

## 2. Cấu trúc thư mục

```
sky-ar/
├── index.html            # Toàn bộ ứng dụng (≈113 KB, trong đó ≈79 KB là dữ liệu sao)
├── .nojekyll             # Báo GitHub Pages phục vụ file tĩnh, không chạy Jekyll
├── README.md             # Giới thiệu ngắn
├── TECHNICAL.md          # Tài liệu này
└── tools/
    └── build_data.py     # Script tạo lại dữ liệu sao từ d3-celestial
```

**Bố cục bên trong `index.html`:**

| Phần | Nội dung |
|---|---|
| `<head>` | Meta cho iOS (toàn màn hình, thêm vào màn hình chính, `viewport-fit=cover`), CSS |
| `<body>` | `<video id="cam">`, `<canvas id="sky">`, thanh trên (hướng, nút dừng, nút cài đặt), thẻ thông tin dưới, nút "bật la bàn", bảng cài đặt, màn hình chào |
| `<script>` thứ nhất | Dữ liệu: `STARS`, `NAMED`, `LINES`, `CONS` |
| `<script>` thứ hai | Logic: tên tiếng Việt, toán thiên văn, cảm biến, vẽ |

---

## 3. Luồng khởi động và quyền truy cập

Ứng dụng cần ba quyền:

| Quyền | API | Ghi chú trên iOS |
|---|---|---|
| Camera | `navigator.mediaDevices.getUserMedia` | Cần HTTPS. Có thể đặt "Cho phép" vĩnh viễn trong *aA › Cài đặt trang web*. |
| Vị trí | `navigator.geolocation` | Như camera. Cần bật "Vị trí chính xác" cho Safari. |
| Chuyển động & hướng | `DeviceOrientationEvent.requestPermission()` | Chỉ gọi được từ một thao tác chạm. iOS không có tùy chọn "luôn cho phép". |

**Lần truy cập đầu tiên:**
1. Hiện màn hình chào (`#start`).
2. Khi người dùng bấm **Mở camera**, hàm `start(false)` lần lượt:
   - xin quyền hướng;
   - mở camera với `facingMode: environment` và độ phân giải mong muốn 1920×1080;
   - khởi động GPS.
3. Nếu camera mở được, ghi `localStorage['skyar-ok'] = '1'`.

**Các lần sau** (đoạn IIFE ở cuối phần khởi động):
1. Nếu có cờ `skyar-ok` và quyền camera chưa bị chặn (kiểm tra qua `navigator.permissions.query({name:'camera'})`), gọi `start(true)` ngay, không hiện màn hình chào.
2. Ứng dụng thử gọi `requestPermission()` mà không cần chạm, có giới hạn chờ 2 giây. Nếu iOS còn nhớ quyền, la bàn chạy luôn.
3. Nếu iOS đã quên quyền, hiện nút vàng **"Chạm vào đây để bật la bàn"** (`#tap`). Lần chạm đầu tiên ở bất kỳ đâu (trừ thanh trên và bảng cài đặt) sẽ xin lại quyền.

**Phương án dự phòng:** nếu sau 1,5 giây vẫn không có dữ liệu hướng và không chờ người dùng chạm, ứng dụng chuyển sang **chế độ kéo tay**: kéo màn hình để xoay hướng nhìn. Chế độ này tự tắt khi có dữ liệu cảm biến. Nếu camera không mở được, nền đổi thành màu đen và ứng dụng vẫn hoạt động như một bản đồ sao.

---

## 4. Định vị GPS

Hàm `startGPS()` dùng hai lệnh:

```js
getCurrentPosition(ok, bad, {enableHighAccuracy:true, maximumAge:0, timeout:15000}); // lấy nhanh tọa độ đầu tiên
watchPosition    (ok, bad, {enableHighAccuracy:true, maximumAge:0, timeout:30000}); // theo dõi liên tục
```

- **`enableHighAccuracy: true`:** dùng GPS thật thay vì chỉ dùng Wi-Fi hoặc trạm phát sóng.
- **`maximumAge: 0`:** không dùng tọa độ cũ đã lưu trong bộ nhớ đệm.
- **Lọc tọa độ xấu:** một tọa độ mới bị bỏ qua nếu sai số lớn hơn 3 lần tọa độ tốt nhận được trong vòng 60 giây trước đó.
- **Lưu tọa độ:** tọa độ gần nhất được ghi vào `localStorage['skyar-loc']` để dùng ngay ở lần mở sau. Nếu chưa từng có tọa độ, ứng dụng tạm dùng TP.HCM (10,78°N; 106,70°E) cho đến khi có tín hiệu GPS đầu tiên.
- **Xử lý lỗi:** nếu người dùng từ chối quyền (mã lỗi 1), ứng dụng hiện hướng dẫn bật lại trong Cài đặt. Các lỗi khác (mất tín hiệu, hết thời gian chờ) sẽ được thử lại sau 5 giây.
- **Hiển thị:** thẻ dưới màn hình luôn ghi `vĩ độ, kinh độ · ±sai số m · giờ`. Dòng này đổi màu cam khi chưa có GPS hoặc sai số trên 500 m.

> Về độ nhạy: sai 1 km vị trí chỉ làm sao lệch khoảng 0,01°. GPS chủ yếu cần để biết vĩ độ (độ cao của cực thiên cầu) và kinh độ (giờ sao địa phương).

---

## 5. Tính toán thiên văn

Vị trí sao và giờ sao được tính lại **mỗi khung hình**. Hành tinh, Mặt Trời và Mặt Trăng được tính lại **mỗi giây**.

### 5.1 Thời gian

```
JD   = Date.now()/86 400 000 + 2 440 587.5          // Ngày Julius (UTC)
d    = JD − 2 451 545.0                              // số ngày từ J2000.0
T    = d / 36 525                                    // thế kỷ Julius
GMST = 280.46061837 + 360.98564736629·d + 0.000387933·T²   (độ)
LST  = GMST + kinh độ                                // giờ sao địa phương
```

Thời gian lấy từ đồng hồ của điện thoại, vốn được iOS đồng bộ qua mạng. Ứng dụng bỏ qua chênh lệch UT1−UTC (dưới 1 giây).

### 5.2 Tuế sai (J2000 → ngày hiện tại)

Dùng mô hình IAU 1976 với ba góc ζ, z, θ (hàm `precession(T)`):

```
ζ = 2306.2181″·T + 0.30188″·T²
z = 2306.2181″·T + 1.09468″·T²
θ = 2004.3109″·T − 0.42665″·T²
```

Đến năm 2026, tuế sai làm sao dịch khoảng 0,36°. Nếu bỏ qua, sai số sẽ thấy được bằng mắt.

### 5.3 Xích đạo → chân trời (ENU)

Hàm `eqToEnu(LST, φ)` trả về ma trận 3×3:

```
E = [ −sin L ,        cos L ,        0     ]
N = [ −sin φ·cos L ,  −sin φ·sin L ,  cos φ ]
U = [  cos φ·cos L ,   cos φ·sin L ,  sin φ ]
```

với L là LST và φ là vĩ độ. Ma trận gộp `EP = E·P` (P là tuế sai) được tính một lần mỗi khung hình. Sau đó mỗi sao chỉ cần một phép nhân ma trận với vector.

### 5.4 Khúc xạ khí quyển

Gần chân trời, khí quyển làm sao trông cao hơn thực tế. Hàm `refract()` dùng công thức Bennett (1982):

```
R (phút cung) = 1.02 / tan(h + 10.3/(h + 5.11))
```

Hiệu chỉnh được áp dụng cho mọi vật có độ cao trên −3,4° (sin h > −0,06). Ở chân trời, sao được nâng lên khoảng 0,5°.

### 5.5 Hành tinh, Mặt Trời, Mặt Trăng

Hàm `bodies()` dùng phương pháp độ chính xác thấp của Paul Schlyter (*"How to compute planetary positions"*):

1. Lấy sáu phần tử quỹ đạo (N, i, w, a, e, M) của từng hành tinh, thay đổi tuyến tính theo d.
2. Giải phương trình Kepler `E − e·sin E = M` bằng phương pháp Newton, 6 vòng lặp.
3. Tính tọa độ nhật tâm hoàng đạo, cộng vector Mặt Trời để ra tọa độ địa tâm.
4. Đổi sang tọa độ xích đạo với độ nghiêng hoàng đạo `ε = 23.4393° − 3.563·10⁻⁷·d`.

**Hiệu chỉnh nhiễu loạn:**
- **Sao Mộc, sao Thổ:** cộng các số hạng chính của nhiễu loạn Mộc–Thổ vào kinh độ hoàng đạo, và vào vĩ độ đối với sao Thổ.
- **Mặt Trăng:** 12 số hạng cho kinh độ (lớn nhất là evection −1,274°·sin(M−2D)) và 5 số hạng cho vĩ độ.
- **Thị sai Mặt Trăng:** vì Mặt Trăng ở gần, người quan sát trên mặt đất thấy nó thấp hơn vị trí địa tâm tối đa 0,95°. Ứng dụng trừ `0.95°·cos(độ cao)` khi vẽ.
- **Pha Mặt Trăng:** `(1 − cos(góc Trăng−Mặt Trời))/2`, hiển thị dưới dạng "% sáng".

Tọa độ hành tinh đã là tọa độ của ngày hiện tại, nên chỉ nhân với ma trận `E`, không nhân thêm tuế sai.

---

## 6. Hướng của điện thoại

### 6.1 Dữ liệu cảm biến

Sự kiện `deviceorientation` cung cấp ba góc Euler theo chuẩn W3C (thứ tự Z-X'-Y''):
- **α (alpha):** quay quanh trục z, từ 0 đến 360°;
- **β (beta):** quay quanh trục x, từ −180 đến 180°;
- **γ (gamma):** quay quanh trục y, từ −90 đến 90°.

Ma trận quay từ hệ thiết bị sang hệ ENU là `R = Rz(α)·Rx(β)·Ry(γ)`.

### 6.2 Đưa alpha về hướng Bắc thật (riêng iOS)

Trên iOS, α chỉ là góc **tương đối**: mốc 0 là hướng của máy lúc trang bắt đầu nhận dữ liệu. Hướng la bàn thật nằm ở `webkitCompassHeading`. Giá trị này là **hướng của cạnh trên điện thoại** chiếu xuống mặt đất, không phải hướng camera:

- Khi camera chĩa xuống hoặc ngang tầm mắt, hai hướng này trùng nhau.
- Khi camera chĩa lên trời (β > 90°), cạnh trên quay về phía sau lưng người dùng, nên la bàn báo ngược 180°.

Phiên bản đầu so la bàn trực tiếp với hướng camera, nên lật Bắc–Nam mỗi khi giơ máy lên trời. Lỗi này đã được sửa như sau.

**Cách tính hiện tại** (hàm `onOri`):

```
Mt      = R(α_tương_đối, β, γ)                    // ma trận tư thế dùng α tương đối
top     = (Mt[1], Mt[4])                           // thành phần Đông, Bắc của cạnh trên máy
hz      = |top|                                    // độ dài hình chiếu ngang
topRel  = atan2(top.E, top.N)                      // hướng cạnh trên theo hệ tương đối
lệch    = topRel − webkitCompassHeading
α_tuyệt_đối = α_tương_đối + headOff
```

Công thức đúng với mọi tư thế, kể cả khi máy nghiêng sang bên (γ ≠ 0).

**Các biện pháp bảo vệ:**

| Biện pháp | Chi tiết |
|---|---|
| Bỏ mẫu không xác định | Chỉ cập nhật khi `hz > 0.5`. Khi cạnh trên gần thẳng đứng (máy cầm dựng, hoặc chĩa thẳng lên thiên đỉnh), hướng của nó không xác định và la bàn rất nhiễu. Lúc đó giữ nguyên độ lệch và chỉ dùng con quay. |
| Hiệu chỉnh nhanh lúc đầu | 30 mẫu đầu dùng hệ số 0,2, sau đó dùng hệ số 0,04 (lọc thông thấp trên vòng tròn). |
| Loại bỏ nhiễu từ | Sau khi đã ổn định, loại mọi mẫu lệch quá 25° so với độ lệch hiện tại, ví dụ khi đi gần xe hay cột sắt. Số mẫu bị loại được đếm ở `rejN`. |

**Kiểm chứng bằng mô phỏng** (`webkitCompassHeading` được giả lập là hướng cạnh trên máy):

- **Code cũ:** sai 180° với mọi tư thế camera chĩa lên trên chân trời.
- **Code mới:** sai 0° trong mọi tư thế đã thử, gồm camera từ −80° đến +88° so với chân trời, có thử thêm γ từ −20° đến 30°.
- **Nhiễu từ +90° kéo dài 1 giây:** độ lệch giữ nguyên, 60/60 mẫu bị loại.

**Dòng chẩn đoán** ở cuối bảng Cài đặt hiển thị α, β, γ, la bàn, sai số la bàn, hướng cạnh trên, `hz`, độ lệch, số mẫu đã hiệu chỉnh và đã loại, cùng hướng và độ cao của camera. Dòng này dùng để gỡ lỗi trên máy thật.

Trên Android, sự kiện `deviceorientationabsolute` cho α tuyệt đối sẵn, nên không cần bước này.

### 6.3 Quaternion và làm mượt

```js
q = qz(α − bù_hướng − alignOff) · qx(β) · qy(γ) · qz(−góc_xoay_màn_hình)
```

- **`góc_xoay_màn_hình`:** lấy từ `screen.orientation.angle`, hoặc `window.orientation` trên iOS cũ. Nhờ đó ứng dụng đúng cả khi cầm ngang.
- **Làm mượt:** mỗi khung hình, quaternion hiện tại tiến 35% về phía quaternion mục tiêu (nlerp, có đảo dấu theo đường ngắn nhất). Cách này lọc rung tay nhưng vẫn phản hồi nhanh.
- **Ma trận camera:** `M = qmat(q)` là ma trận quay từ hệ camera sang ENU. Hướng nhìn của camera là `−cột z` của M. Từ đó tính phương vị và độ cao hiển thị ở thanh trên.

### 6.4 Định vị lại la bàn

Trong bảng Cài đặt, mục **La bàn** hiện trạng thái nguồn hướng (la bàn kèm sai số, đã căn theo sao, chế độ kéo tay) và có hai nút.

**Hiệu chỉnh lại la bàn** (`recal()`):
- Xóa độ lệch đã học (`headOff`, `calN`, `rejN`), xóa phần căn theo sao (`alignOff`) và mở khóa la bàn.
- Mở hộp hướng dẫn `#cal` với thanh tiến trình theo số mẫu hợp lệ (30 mẫu).
- Lời nhắc thay đổi theo tình huống:
  - chưa có cảm biến;
  - cạnh trên điện thoại gần thẳng đứng (`hz ≤ 0.5`): nhắc hạ camera về phía chân trời;
  - `webkitCompassAccuracy > 20°`: nhắc lắc hình số 8 và tránh xa kim loại;
  - đang đọc mẫu.
- Tự đóng sau 1,2 giây khi đủ 30 mẫu và sai số ≤ 20°.
- iOS không cho web gọi màn hình hiệu chỉnh la bàn của hệ thống, nên ứng dụng chỉ hướng dẫn thao tác.

**Căn theo sao** (`openAlign()` / `doAlign()`). Cách này chính xác nhất vì loại bỏ hoàn toàn nhiễu từ trường:
1. Hiện danh sách thiên thể đang ở độ cao 5–75°:
   - Mặt Trăng và các hành tinh (không có Mặt Trời);
   - các sao có cấp ≤ 2,3.
   Mỗi mục ghi kèm hướng và độ cao để dễ tìm.
2. Người dùng chọn một mục. Ứng dụng vẽ vòng tròn nét đứt tại vị trí dự đoán của thiên thể, hoặc mũi tên ở mép màn hình nếu nó nằm ngoài khung hình.
3. Người dùng đưa tâm ngắm vào thiên thể thật rồi bấm **Khớp**:
   - **Kiểm tra độ cao:** nếu độ cao camera lệch quá 8° so với độ cao của thiên thể, ứng dụng từ chối và nhắc ngước lên hoặc hạ xuống. Độ cao đo bằng gia tốc kế rất chính xác, nên lệch lớn nghĩa là tâm ngắm chưa nằm trên mục tiêu.
   - **Căn chỉnh:** `alignOff += phương_vị(thiên_thể) − phương_vị(camera)`. Khi dựng tư thế, ứng dụng trừ `alignOff` khỏi α (áp dụng cả cho chế độ kéo tay).
   - **Khóa la bàn:** `compassLock` được đặt, độ lệch la bàn ngừng cập nhật. Từ đó hướng chỉ dựa vào con quay, vốn trôi rất chậm.
   - Bấm "Hiệu chỉnh lại la bàn" để bỏ khóa.
4. `alignOff` không được lưu qua lần mở sau, vì mốc của con quay iOS đổi mỗi phiên.

---

## 7. Phép chiếu lên màn hình

Ứng dụng dùng mô hình camera lỗ kim (pinhole):

```
c  = Mᵀ · w                      // vector ENU w đổi sang hệ camera
nếu −c.z < 0.12  → bỏ qua        // vật ở sau lưng hoặc quá sát mép
x  = W/2 + f · c.x / (−c.z)
y  = H/2 − f · c.y / (−c.z)
```

**Tiêu cự f (pixel màn hình)** được tính theo khung hình video:

```
s = max(W / videoWidth, H / videoHeight)       // tỉ lệ của object-fit: cover
f = s · max(videoWidth, videoHeight) / 2 / tan(FOV/2)
```

FOV là góc nhìn theo cạnh dài của khung video. Mặc định **66°**, ước tính cho camera chính 24 mm của iPhone 14 Pro Max khi quay video 16:9 có chống rung. Người dùng có thể chỉnh từ 30° đến 100°.

---

## 8. Vẽ và giao diện

**Các lớp hiển thị:**
- Lớp nền là `<video>` với `object-fit: cover`.
- Lớp phủ là `<canvas>` toàn màn hình, tỉ lệ điểm ảnh `min(devicePixelRatio, 2.5)` để cân bằng giữa độ nét và hiệu năng.

**Thứ tự vẽ trong mỗi khung hình (`frame()`):**
1. Đường chân trời (màu xanh lá) và 8 hướng: B, ĐB, Đ, ĐN, N, TN, T, TB.
2. Sao: bán kính `max(0.7, (2.9 − 0.5·cấp sao)·zoom)`. Màu lấy từ chỉ số màu B−V, từ xanh trắng đến cam đỏ. Sao dưới chân trời mờ đi còn 25%.
3. Đường nối chòm sao:
   - Mỗi đoạn được cắt bớt 6 px ở hai đầu để không che sao.
   - **Chòm đang ở tâm** được tô vàng, nét 2,2 px, còn lại màu xanh nhạt.
   - **Chòm ở tâm** là chòm có đoạn thẳng gần tâm màn hình nhất, trong bán kính 28% cạnh ngắn của màn hình.
4. Hiệu ứng phát sáng: vẽ một ảnh gradient tỏa tròn (tạo sẵn một lần) tại mỗi sao thuộc hình chòm sao. Đây là phần "làm sáng các sao".
5. Tên chòm sao: tên tiếng Việt in đậm, tên Latin in nghiêng bên dưới. Vị trí đặt tên lấy từ d3-celestial. Nếu điểm đó nằm ngoài màn hình, tên được đặt ở trọng tâm các sao đang thấy.
6. Tên các sao sáng (cấp nhỏ hơn 2,6, có tên riêng).
7. Hành tinh, Mặt Trăng, Mặt Trời: chấm tròn phát sáng, có vòng và nhãn.
8. Tâm ngắm ở giữa màn hình.

**Thông tin trên giao diện** (cập nhật 4 lần mỗi giây):
- **Thanh trên:** hướng nhìn, ví dụ "Nam 182° · cao 42°".
- **Thẻ dưới:** tên chòm sao hoặc hành tinh ở tâm, kèm ghi chú ngắn cho 17 chòm phổ biến.
- **Dòng trạng thái:** tọa độ GPS, cảnh báo. Khi `webkitCompassAccuracy > 25°`, ứng dụng nhắc lắc máy theo hình số 8 để hiệu chỉnh la bàn.

**Hiệu năng:** mỗi khung hình xử lý 2.309 sao và 884 đỉnh đường nối, mỗi điểm hai phép nhân ma trận 3×3. Tổng cộng chỉ cỡ vài chục nghìn phép tính, dư sức đạt 60 khung hình mỗi giây trên iPhone.

---

## 9. Cài đặt người dùng

Các nút ở thanh trên (dừng hình, cài đặt) dùng nền đặc `#1b2132` có viền sáng, không dùng hiệu ứng kính mờ, để nhìn rõ trên mọi nền camera.


Cài đặt được lưu trong `localStorage['skyar']`:

| Khóa | Mặc định | Ý nghĩa |
|---|---|---|
| `fov` | 66 | Góc nhìn cạnh dài của camera (độ) |
| `off` | 0 | Bù hướng la bàn, từ −40° đến +40° |
| `mag` | 4.5 | Chỉ vẽ sao sáng hơn cấp này. Ở thành phố nên đặt khoảng 3. |
| `names` | true | Hiện tên sao sáng |
| `plan` | true | Hiện hành tinh, Mặt Trăng, Mặt Trời |
| `hor` | true | Hiện đường chân trời và hướng |
| `lat` | true | Hiện tên Latin của chòm sao |

Các khóa `localStorage` khác:

| Khóa | Ý nghĩa |
|---|---|
| `skyar-loc` | Tọa độ GPS gần nhất `[vĩ, kinh]` |
| `skyar-ok` | Đã cấp quyền thành công, lần sau bỏ qua màn hình chào |

**Nút dừng hình:** giữ nguyên hướng nhìn hiện tại, nhưng sao vẫn chạy theo thời gian.

---

## 10. Dữ liệu và tài nguyên sử dụng

### 10.1 Dữ liệu thiên văn

| Dữ liệu | Nguồn | Nội dung trong app |
|---|---|---|
| Sao | [d3-celestial](https://github.com/ofrohn/d3-celestial) `data/stars.6.json`, lấy từ danh mục **Hipparcos** (ESA) | 2.309 sao có cấp ≤ 5,3. Mỗi sao gồm RA, Dec (J2000, độ), cấp sao, chỉ số B−V. |
| Tên sao | d3-celestial `data/starnames.json` | 98 sao có tên riêng và cấp < 2,6 (Sirius, Vega, Betelgeuse…). |
| Đường nối chòm sao | d3-celestial `data/constellations.lines.json` | Đủ 88 chòm sao IAU, dạng danh sách các đường gấp khúc. |
| Tên và vị trí đặt tên | d3-celestial `data/constellations.json` | Tên Latin, vị trí đặt nhãn, hạng độ nổi bật. |
| Tên tiếng Việt | Tự soạn (đối tượng `VI` trong code) | Tên Hán-Việt quen dùng: Đại Hùng, Lạp Hộ, Thiên Yết, Thiên Hậu… |
| Ghi chú chòm sao | Tự soạn (đối tượng `NOTE`) | 17 chòm phổ biến |

Gói npm `d3-celestial` phiên bản 0.7.35, giấy phép **BSD-3-Clause**, © 2015 Olaf Frohn. Giấy phép BSD-3 yêu cầu giữ thông báo bản quyền khi phân phối lại dữ liệu, nên khi sửa repo cần giữ lại phần ghi công này.

**Tạo lại dữ liệu:**

```bash
npm pack d3-celestial && tar xzf d3-celestial-*.tgz
python3 tools/build_data.py package/data data.js
# rồi dán nội dung data.js vào <script> dữ liệu trong index.html (thay 4 hằng STARS, NAMED, LINES, CONS)
```

Muốn hiển thị nhiều sao hơn, đổi ngưỡng `m>5.3` trong script và dùng `stars.8.json`. Lưu ý dung lượng file sẽ tăng nhanh.

### 10.2 Thuật toán và tham khảo

| Thành phần | Tài liệu |
|---|---|
| Giờ sao GMST | Meeus, *Astronomical Algorithms*, 2nd ed., chương 12 |
| Tuế sai | Lieske et al. 1977 (IAU 1976), Meeus chương 21 |
| Khúc xạ | Bennett 1982, Meeus chương 16 |
| Hành tinh, Mặt Trăng | Paul Schlyter, *How to compute planetary positions* (stjarnhimlen.se) |
| Màu sao theo B−V | Phép nội suy gần đúng tự viết |
| Hướng thiết bị | W3C *DeviceOrientation Event Specification*; Apple WebKit `webkitCompassHeading` |

### 10.3 API trình duyệt

`getUserMedia`, `Geolocation`, `DeviceOrientationEvent` (cùng `requestPermission` trên iOS), `Permissions API`, `Screen Orientation`, `Canvas 2D`, `localStorage`, `requestAnimationFrame`.

### 10.4 Thư viện ngoài

**Không có.** Font dùng font hệ thống (`-apple-system`). Sau lần tải đầu, ứng dụng không cần mạng nữa, trừ việc tải lại trang.

---

## 11. Độ chính xác và kiểm chứng

Đã đối chiếu với **Astropy** (thư viện thiên văn chuẩn của Python), không tính khúc xạ, tại Hà Nội (21,0285°N; 105,8542°E) lúc 2026-12-18 17:00 UTC:

| Thiên thể | App (phương vị / độ cao) | Astropy | Sai lệch |
|---|---|---|---|
| Polaris | 359,56° / 21,50° | 359,56° / 21,50° | 0,00° |
| Sirius | 159,78° / 50,00° | 159,77° / 50,00° | 0,01° |
| Betelgeuse | 175,87° / 76,35° | 175,84° / 76,35° | ≈0,01° (ở độ cao 76°, sai 0,03° phương vị chỉ tương ứng ≈0,01° trên bầu trời) |
| Capella | 346,43° / 64,05° | 346,44° / 64,05° | 0,01° |
| Sao Hỏa | 85,34° / 20,67° | 85,34° / 20,67° | 0,00° |
| Sao Mộc | 86,79° / 31,25° | 86,79° / 31,25° | 0,00° |
| Sao Thổ | 267,14° / 9,78° | 267,13° / 9,78° | 0,01° |
| Mặt Trời | 147,05° / −87,17° | 147,00° / −87,16° | ≈0,01° |
| Mặt Trăng | 274,14° / 15,84° | 274,17° / 14,95° | 0,9° (*) |

(*) Bảng so sánh dùng tọa độ địa tâm của app, trong khi Astropy cho vị trí nhìn từ mặt đất. Phần bù thị sai 0,95°·cos(h) được áp dụng khi vẽ, sẽ đưa độ cao về khoảng 14,93°. Bước bù này chưa được chạy đối chiếu riêng với Astropy.

**Kết luận:** phần tính toán chính xác dưới 0,05°. Sai số thực tế trên màn hình chủ yếu đến từ phần cứng:

| Nguồn sai số | Mức điển hình | Cách khắc phục |
|---|---|---|
| La bàn từ tính | 2–10° (lớn hơn gần kim loại, xe, nhà bê tông) | Lắc hình số 8, đứng xa vật kim loại, chỉnh "Bù hướng la bàn" |
| Độ lệch từ (Bắc từ so với Bắc thật) | ≈ −1° đến 0° ở Việt Nam | Không đáng kể. Có thể bù bằng "Bù hướng la bàn". |
| FOV ước lượng | vài % | Chỉnh "Góc nhìn camera" |
| Tiếp xúc giữa camera và con quay | <1° | Không cần xử lý |

---

## 12. Triển khai

- **Hosting:** GitHub Pages, deploy từ nhánh `main`, thư mục gốc `/`.
- **HTTPS:** bắt buộc với camera, vị trí và cảm biến trên iOS. GitHub Pages cung cấp sẵn.
- **Cập nhật:** sửa `index.html` rồi push lên `main`. Trang được build lại sau khoảng 1–2 phút. Trên iPhone, có thể cần kéo xuống tải lại trang hoặc đóng và mở lại tab.
- **Chạy thử trên máy tính:** mở `index.html` trực tiếp. Nếu không có cảm biến, ứng dụng tự chuyển sang chế độ kéo chuột. Để thử camera trên điện thoại trong mạng nội bộ, cần một server có HTTPS.

---

## 13. Giới hạn đã biết

- Quyền **Chuyển động & hướng** trên iOS không thể đặt "luôn cho phép". Đôi khi người dùng cần chạm một lần để cấp lại.
- Ứng dụng không mô phỏng độ sáng bầu trời (ban ngày, ô nhiễm ánh sáng). Nó vẽ mọi sao đến cấp đã chọn.
- Ứng dụng chưa có sao Thiên Vương, sao Hải Vương, tinh vân, Ngân Hà hay vệ tinh nhân tạo.
- Mô hình hành tinh có độ chính xác thấp: khoảng 1–2 phút cung cho hành tinh và khoảng vài phút cung cho Mặt Trăng trong vài thế kỷ quanh năm 2000. Mức này đủ cho AR.
- Ứng dụng giả định camera chính. Nếu trình duyệt chọn camera góc siêu rộng hoặc tele, cần chỉnh FOV.
- Ứng dụng không bù thời gian trễ giữa khung hình camera và cảm biến. Khi xoay máy nhanh, hình vẽ có thể trễ nhẹ.

---

## 14. Hướng dẫn bảo trì

| Muốn thay đổi | Chỗ cần sửa trong `index.html` |
|---|---|
| Tên tiếng Việt, ghi chú | Hằng `VI`, `NOTE` |
| Giá trị mặc định | Hằng `DEF` |
| Màu đường và chữ | Biến CSS `--gold`, `--line` và các chuỗi `rgba(...)` trong `frame()` |
| Độ mượt khi xoay | Hệ số `k=.35` trong `frame()`. Nhỏ hơn thì mượt hơn nhưng trễ hơn. |
| Tốc độ hiệu chỉnh la bàn | Hệ số `.2` / `.04` và ngưỡng loại `25` trong `onOri()` |
| Ngưỡng chọn "chòm ở tâm" | `bestD=Math.min(W,H)*.28` |
| Thêm thiên thể | Mảng `PL` (phần tử quỹ đạo theo Schlyter) trong `bodies()` |

**Quy ước code:**
- Mọi logic nằm trong một khối `{ … }` để không làm bẩn phạm vi toàn cục.
- Dữ liệu là mảng phẳng để tải và duyệt nhanh. Mỗi sao chiếm 4 số: `[ra, dec, mag, bv]`.
