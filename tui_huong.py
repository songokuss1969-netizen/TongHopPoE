"""Trang Hướng dẫn trong cửa sổ Overlay PoE. Sửa chữ thì sửa ở BAI.

Mỗi bài: (mã, tên, một câu để làm gì, các bước, điều nên biết). Mã trùng mã plugin thì có nút mở thẳng plugin đó.
{boss}, {atlas}... được thay bằng phím người dùng đang đặt.
"""
VANG, XANH, MO, CAM = "#efd28f", "#7fd8c4", "#adbac4", "#ffb779"
TU_BAM = "Tool tự bấm thay bạn. Việc này có thể trái luật của game và làm tài khoản bị khóa."
BAI = (
    ("dau", "Bắt đầu", "Ba bước để overlay hiện trong game.",
     ("Trong game, vào phần hình ảnh và chọn Windowed Fullscreen.",
      "Mở Path of Exile 2. Khung nổi tự hiện khi game ở trước mặt.",
      "Chọn plugin ở cột trái, bấm Đã tắt • Bật ở góc phải. Leveling và Profit map bật sẵn. Auto Flask còn phải tích ô Bật của từng bình."),
     ("Kéo khung để dời chỗ. Góc khung có ổ khóa để giữ yên và dấu X để tắt.",
      "Bánh răng ở mép trên màn hình, hoặc {chinh}, mở lại cửa sổ này. Vướng thì kéo nó sang chỗ khác. {an} ẩn, hiện overlay.",
      "Bấm X ở cửa sổ này là ẩn xuống cạnh đồng hồ, overlay vẫn chạy. Muốn tắt thì bấm Thoát hẳn.",
      "Nhiều plugin đọc bộ nhớ của game, vài plugin tự bấm phím hay chuột. Có rủi ro cho tài khoản, chỉ bật thứ bạn cần.")),
    ("lv", "Leveling", "Nhắc thưởng, đường đi, boss và chỗ farm exp khi chạy act.",
     ("Cứ chơi bình thường. Vào khu có thưởng vĩnh viễn thì khung nhắc tự hiện.",
      "Cần xem thêm thì bấm phím, bấm lại để đóng: {boss} mẹo đánh boss, {duong} thứ tự đi map, {khu} việc trong khu, {thuong} thưởng còn thiếu, {exp} farm exp ở đâu.",
      "Lấy thưởng rồi mà tool vẫn nhắc: vào mục Thưởng, bấm Đánh dấu."),
     ("Chữ đỏ báo lệch cấp là bạn đang bị trừ exp ở khu đó.",)),
    ("pm", "Profit map", "Đếm đồ rơi, trừ cost, ra lãi mỗi map và mỗi giờ.",
     ("Mục Farm: gõ mức Chỉ tính món từ. Đó là giá của một cái, 0 là tính hết.",
      "Mục Cost: nhập giá map và tablet đang dùng, rồi bấm Lưu.",
      "Bấm Bắt đầu farm hoặc {farm}, rồi chạy map.",
      "Farm xong bấm Dừng farm để xem tổng kết."),
     ("Chỉ đếm món loot filter của bạn hiện. Map chạy khi chưa bấm Bắt đầu thì không được tính.",
      "Base hay unique tool không tự tính được: mục Các map, bấm + Tiền, rê vào món rồi Ctrl+C.",
      "Muốn làm lại từ đầu: dừng farm, ở cuối mục Farm bấm Xóa hết dữ liệu farm. Cost và cài đặt vẫn giữ.",
      "{pm} bật, tắt bảng profit trong game. Lúc đang farm, plugin này đọc bộ nhớ của game.")),
    ("af", "Auto Flask", "Tự bấm bình máu và mana khi xuống thấp.",
     ("Ở trang Hai bình, gõ Ngưỡng %, rồi bấm ô Phím và nhấn đúng phím bình trong game.",
      "Tích Chạy thử trước: tool chỉ báo lúc nào sẽ bấm, chưa bấm thật.",
      "Thấy đúng thì bỏ Chạy thử, tích ô Bật của từng bình."),
     ("Mỗi lần mở overlay, bình tự về tắt. Muốn giữ thì tích Tự bật lại khi mở overlay.",
      "Không uống trong thị trấn, lúc mở chat, và trong hideout nếu chưa tích Chạy cả trong hideout.",
      "Luật tự đặt: bấm một phím khi mọi điều kiện bạn chọn đều đúng, ví dụ có 3 quái Rare ở gần.",
      TU_BAM)),
    ("radar", "Radar", "Hiện quái, rương, cổng, người chơi và đường đi trên bản đồ của game.",
     ("Bật plugin. Chấm màu tự hiện trên minimap.",
      "Bấm Tab trong game để xem cả bản đồ và tên các mốc.",
      "Nhiều chấm quá thì tắt bớt từng loại ở trang Radar."),
     ("Trong act, đường dẫn ưu tiên chỗ có Passive và Spirit.", "Plugin này đọc bộ nhớ của game.")),
    ("rune", "Runecraft Helper", "Chỉ chỗ đặt thuốc nổ Expedition và dòng rune đáng bấm.",
     ("Tới bãi Expedition, tool tự tính đường khi bạn chưa đặt quả nào. Muốn tính lại thì bấm nút ở trên ô thuốc hoặc Shift trái, nút xanh lá là nên bấm.",
      "Đặt theo vòng đánh số dưới đất. Quả kế tiếp màu vàng, quả đã đặt có dấu ✓. Bãi nổ xong thì chỉ dẫn mới ẩn.",
      "Chân mỗi cột ghi quả thứ mấy, rune nên lan và dòng nên chọn. TRƯỢT là cột chưa nằm trong vùng nổ. Cột ở xa chỉ hiện ra khi bạn lại gần: nút sẽ ghi có mấy cột mới, bấm để tính lại.",
      "Đổi phím: ở trang cài đặt, bấm vào ô phím rồi nhấn phím muốn dùng. Số thì gõ thẳng vào ô.",
      "Mở bảng Runeshape: bấm dòng có khung xanh và chữ CHỌN. Giá nằm trong dòng, giá cao nhất viền xanh, bên phải là rune sẽ lan sang cột sau. Có dòng lan được rune đẹp thì CHỌN dòng đó trước. Không có thì dòng nhiều wave quái nhất, bằng wave thì nhiều rune đẹp nhất, vẫn bằng mới xét thưởng từ 1 divine. Cột đã dùng Liquid Verisium thì không còn gì để chọn."),
     ("Mất trạm nổ: đứng sát quả cuối rồi bấm nút để nối tiếp.",
      "Đường nối che mắt thì giảm Độ đậm phần nối.",
      "Trang Cách nối để chọn một trong bốn chế độ, chế độ đang dùng có dấu ✓. Chơi party có buff drop thì chọn Đi party: đường nối và dòng CHỌN tính chung cả bãi, rune đẹp nổ sớm để lan sang thật nhiều wave quái, giá thưởng chỉ xét khi ngang nhau. Trang Điểm rune để chấm từng rune, 0 là bỏ qua.",
      "Chưa chỉ được thì mở bản đồ (Tab), phía trên có ghi lý do.",
      "Plugin này đọc bộ nhớ của game.")),
    ("atlas", "Atlas", "Tìm map và vẽ đường tới đó trên Atlas.",
     ("Mở Atlas trong game, thanh Tìm map tự hiện phía trên.",
      "Gõ tên map hoặc nội dung, ví dụ Breach, rồi bấm một kết quả để vẽ đường.",
      "Bấm Mở rộng hoặc {atlas} để mở đủ các trang: Chỉ đường, Ritual, Hideout, Hiển thị.",
      "Chữ nhiều quá thì chọn mức Gọn.",
      "Đổi cỡ chữ, độ đậm, tắt đường kẻ của từng mục: trang Hiển thị, bấm Chỉnh riêng từng mục."),
     ("Hideout có thưởng đắt được báo bằng nhãn vàng. Đổi mức div ở trang cài đặt Atlas.",
      "Thưởng Ritual là tool đoán, có thể sai.", "Plugin này đọc bộ nhớ của game.")),
    ("guong", "Grand Mirror", "Đếm map lân cận để chọn chỗ đặt gương. Đang phát triển, đừng dùng.",
     ("Chưa nên bật. Số hiện ra chỉ là ước tính, chưa thử với game thật.",),
     ("Ai muốn thử: trong Atlas, rê vào map rồi nhấn {guong_ok} nếu game cho đặt, {guong_ko} nếu bị chặn.",)),
    ("nk_at", "Nhật ký Atlas", "Ghi thay đổi của Atlas, dùng kèm Grand Mirror.",
     ("Chỉ bật khi muốn thử Grand Mirror.", "Mở Atlas trong game là tool tự ghi."),
     ("Nhật ký chỉ lưu trên máy bạn, không ghi ảnh, tên tài khoản hay chat.",)),
    ("wisp", "Ritual Wisp Alert", "Vẽ vòng tầm quanh wisp của Ritual.",
     ("Bật plugin rồi vào Ritual có wisp.",
      "Vòng vàng là bạn đang ở ngoài tầm. Vòng xanh là đã ở trong tầm."),
     ("Vòng lệch so với game thì chỉnh Bán kính, Lệch X, Lệch Y. Màu cũng đổi được.",
      "Plugin này đọc bộ nhớ của game.")),
    ("nhat", "Pickup Helper", "Giữ phím thì tool tự nhặt đồ dưới đất.",
     ("Mục Bộ lọc: chọn nhóm món muốn nhặt. Sáng là nhặt.",
      "Trong game, giữ {nhat_giu}. Chuột tự tới từng món và bấm, món gần trước.",
      "Thả phím là dừng."),
     ("Chỉ nhặt món mà loot filter của bạn đang hiện.",
      "Thêm riêng một món: rê chuột lên món đó rồi bấm {nhat_them}.",
      "Đổi phím: ở trang cài đặt, bấm vào ô phím rồi nhấn phím muốn dùng. Esc là hủy.",
      "Không nhặt thì đọc dòng chữ Pickup Helper hiện trong game, nó ghi lý do.",
      TU_BAM)),
    ("cat", "Cất đồ Stash", "Bấm một nút để cất cả túi vào Stash.",
     ("Ở trang cài đặt, đánh dấu ✓ các ô muốn giữ lại trong túi.",
      "Trong game, mở Stash và túi đồ. Hai nút hiện cạnh túi.",
      "Tự chia tab: đồ tự vào tab theo Affinity. Vào tab này: tất cả vào tab đang mở."),
     ("Muốn dừng thì nhấn Esc hoặc kéo chuột.",
      "Lần đầu thử với vài món rẻ. Game phải để tiếng Anh.",
      "Phím {cat} cũng cất được, theo kiểu Tự chia tab.",
      TU_BAM)),
    ("macro", "Macro click", "Giữ Ctrl và chuột trái để click liên tục.",
     ("Bật plugin, gõ Delay mỗi click. 50 ms là khoảng 20 click mỗi giây.",
      "Trong game, giữ Ctrl trước rồi giữ chuột trái.",
      "Thả một trong hai là dừng."),
     ("Chỉ chạy khi game ở trước mặt. Giữ thêm Shift hoặc Alt thì không chạy.", TU_BAM)),
    ("chup", "Chụp màn hình", "Nhấn một phím để chụp game rồi dán vào khung chat.",
     ("Vào Cài đặt chung, mục Chụp ảnh, bấm vào phím rồi nhấn phím bạn muốn. Phím đang đặt: {chup}.",
      "Trong game, nhấn phím đó. Có dòng chữ báo đã chụp.",
      "Sang khung chat, bấm Ctrl+V."),
     ("Ảnh có cả khung của overlay, tiện khi báo lỗi. Ảnh cũng được lưu, bấm Mở thư mục ảnh để xem.",
      "Phím đã đặt thì game không nhận nữa, nên chọn phím game không dùng.")),
    ("loi", "Khi không chạy", "Các lỗi hay gặp và cách xử lý.",
     ("Không thấy khung nổi: game phải ở Windowed Fullscreen, overlay phải đang bật. Nhấn {an} để hiện lại.",
      "Không thấy plugin nào đọc bộ nhớ hoạt động: bật plugin, vào hẳn trong map, đợi vài giây.",
      "Phím không ăn: trang cài đặt có chữ bị chiếm cạnh phím thì bấm vào phím đó để đổi.",
      "Mất cửa sổ này: bấm biểu tượng Overlay PoE cạnh đồng hồ. Không thấy thì bấm mũi tên ^.",
      "Nhãn lệch hoặc mất sau khi game cập nhật: bấm Kiểm tra cập nhật ở cửa sổ chính."),
     ("Vẫn lỗi thì bấm Thoát hẳn rồi mở lại Overlay PoE.",)),
)


def phim(d):
    """Phím đang đặt cho từng việc, để hướng dẫn luôn đúng với máy này."""
    from tui_nhat import cau_hinh
    n = cau_hinh(d.get("nhat_cfg"))
    p = {k: "chưa đặt phím" for k in ("boss", "duong", "khu", "thuong", "exp", "pm", "farm", "an", "chinh", "atlas", "cat", "chup")}
    p.update({k: v for k, v in (d.get("phim") or {}).items() if v})
    return {**p, "nhat_giu": n["giu"], "nhat_them": n["them"], "guong_ok": "Ctrl+Shift+F8", "guong_ko": "Ctrl+Shift+F7"}


def bai(ma):
    return next((x for x in BAI if x[0] == ma), None)


def ve(b, than, L, N, hang, px, d):
    ds = [x for x in BAI if x[0] in b.mo_trang or x[0] in ("dau", "chup", "loi")]      # plugin không có ở bản này thì không có bài
    nay = bai(getattr(b, "huong", None))
    if not nay:
        L(than, "Bấm một mục để xem cách dùng.", MO, 12).pack(anchor="w", pady=(0, px(4)))
        for ma, ten, y, *_ in ds:
            h = hang()
            N(h, ten, lambda ma=ma: setattr(b, "huong", ma), ma == "dau", width=16, anchor="w").pack(side="left", padx=(0, px(10)))
            L(h, y, MO, 12, wraplength=px(300)).pack(side="left")
        return
    ma, ten, y, buoc, biet = nay
    p = phim(d)
    h = hang()
    N(h, "‹  Mục lục", lambda: setattr(b, "huong", None), phu=True).pack(side="left", padx=(0, px(10)))
    L(h, ten, VANG, 16, True).pack(side="left")
    if ma in b.mo_trang:
        N(h, "Mở " + ten, lambda: b.gui(su="mo_trang", ma=ma)).pack(side="right")
    L(than, y, XANH, 13, True, wraplength=px(450)).pack(anchor="w", pady=(px(6), px(8)))
    for i, t in enumerate(buoc, 1):
        h = hang()
        L(h, "•" if ma in ("loi", "guong", "nk_at") else str(i), VANG, 13, True, width=2).pack(side="left", anchor="n")
        L(h, t.format(**p), wraplength=px(425)).pack(side="left")
    L(than, "Nên biết", VANG, 13, True).pack(anchor="w", pady=(px(10), px(2)))
    for t in biet:
        L(than, t.format(**p), CAM if t is TU_BAM or "rủi ro" in t else MO, 12, wraplength=px(450)).pack(anchor="w", pady=px(3))
    i = [x[0] for x in ds].index(ma)
    h = hang()
    h.pack_configure(pady=(px(12), 0))
    if i + 1 < len(ds):
        N(h, "Tiếp: %s  ›" % ds[i + 1][1], lambda: setattr(b, "huong", ds[i + 1][0]), True).pack(side="left")
