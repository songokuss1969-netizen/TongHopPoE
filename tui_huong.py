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
      "Bảng Rune trên map liệt kê mọi cột chưa nổ: quả thứ mấy, số wave, rune lan được kèm điểm và thưởng. Chữ đậm là rune tool định lan. Kéo để dời, ổ khóa để ghim cho chuột bấm xuyên qua, dấu X để tắt. Đổi màu, mức giá và cỡ chữ ở trang Bảng rune.",
      "Thưởng từ mấy divine mới hiện trên bản đồ: gõ số ở trang Hiển thị, mục Hiện thưởng từ.",
      "Đổi phím: ở trang cài đặt, bấm vào ô phím rồi nhấn phím muốn dùng. Số thì gõ thẳng vào ô.",
      "Mở bảng Runeshape: bấm dòng có khung xanh và chữ CHỌN. Giá nằm trong dòng, giá cao nhất viền xanh, bên phải là rune sẽ lan sang cột sau. Có dòng lan được rune đẹp thì CHỌN dòng đó trước. Không có thì dòng nhiều wave quái nhất, bằng wave thì nhiều rune đẹp nhất, vẫn bằng mới xét thưởng từ 1 divine. Cột đã dùng Liquid Verisium thì không còn gì để chọn."),
     ("Mất trạm nổ: đứng sát quả cuối rồi bấm nút để nối tiếp.",
      "Đường nối che mắt thì giảm Độ đậm phần nối.",
      "Trang Cách nối để chọn một trong bốn chế độ, chế độ đang dùng có dấu ✓. Chơi party có buff drop thì chọn Đi party: đường nối và dòng CHỌN tính chung cả bãi, rune đẹp nổ sớm để lan sang thật nhiều wave quái, giá thưởng chỉ xét khi ngang nhau. Trang Điểm rune để chấm từng rune, 0 là bỏ qua.",
      "Độ dài dây và vùng nổ tự tính theo map: tool cộng mod của map và tablet, Grand Expedition thì dùng số lớn hơn. Khi khác bãi thường, phía trên bản đồ (Tab) có ghi số đang dùng. Muốn tự gõ thì tắt dòng Tự tính dây và vùng nổ.",
      "Chưa chỉ được thì mở bản đồ (Tab), phía trên có ghi lý do.",
      "Plugin này đọc bộ nhớ của game.")),
    ("atlas", "Atlas", "Tìm map và vẽ đường tới đó trên Atlas.",
     ("Mở Atlas trong game, thanh Tìm map tự hiện phía trên.",
      "Gõ tên map hoặc nội dung, ví dụ Breach, rồi bấm một kết quả để vẽ đường.",
      "Bấm Mở rộng hoặc {atlas} để mở đủ các trang: Chỉ đường, Ritual, Hideout, Hiển thị.",
      "Chữ nhiều quá thì chọn mức Gọn.",
      "Đầu mỗi trang có nút bật tắt cả phần đó, tab có dấu ● là đang bật, ○ là đang tắt. Tắt rồi cài đặt vẫn còn.",
      "Ngay dưới nút đó là màu, cỡ chữ, độ dày và đậm nhạt của những thứ phần đó vẽ."),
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
    ("nhat", "Pickup Helper", "Giữ hoặc nhấn một phím thì tool tự nhặt đồ dưới đất.",
     ("Trang Chung, Cách dùng phím: chọn Giữ để nhặt, hoặc Nhấn để bật / tắt.",
      "Trang Bộ lọc: chọn nhóm món muốn nhặt, sáng là nhặt. Hoặc bật Chỉ nhặt món đáng giá rồi gõ mức Chaos hay Divine.",
      "Trong game, {nhat_dung}. Chuột tự tới từng món và bấm, món gần trước."),
     ("Chỉ nhặt món mà loot filter của bạn đang hiện.",
      "Kiểu bật tắt: đang bật thì trong game có dòng chữ xanh. Mở túi, rương, bản đồ hay gõ chat thì tạm nghỉ. Rời cửa sổ game hoặc túi đầy thì tự tắt.",
      "Lọc theo giá: tính giá cả chồng theo poe.ninja, không cần bật Loot Value. Món chưa có giá, như đồ Rare và Magic, thì không nhặt. Lúc này nhóm món và Whitelist tạm không dùng.",
      "Thêm riêng một món: rê chuột lên món đó rồi bấm {nhat_them}.",
      "Đổi phím: ở trang cài đặt, bấm vào ô phím rồi nhấn phím muốn dùng. Esc là hủy.",
      "Không nhặt thì đọc dòng chữ Pickup Helper hiện trong game, nó ghi lý do.",
      TU_BAM)),
    ("gia", "Loot Value", "Ghi giá ngay cạnh món đồ trong game.",
     ("Bật plugin. Giá hiện cạnh nhãn đồ dưới đất, trong ô của Stash, thưởng Ritual và Currency Exchange.",
      "Chỗ nào không cần thì tắt ở trang Hiện giá. Túi đồ tắt sẵn.",
      "Rối mắt thì gõ số lớn hơn vào Chỉ hiện từ. Món từ mức Tô nổi trở lên có màu khác và chữ to hơn.",
      "Cỡ chữ, độ đậm, màu và chỗ đặt giá: trang Chữ và màu."),
     ("Giá là của cả chồng, lấy từ poe.ninja, cùng bảng với Profit map.",
      "Có giá: currency và các món bán trên sàn, đồ unique. Đồ Rare, Magic và base thì không có.",
      "Unique chưa giám định được nhận theo hình nên có ghi cả tên. Dấu ? là nhãn chưa chắc của món nào.",
      "Món loot filter ẩn thì không có giá. Rê vào một món trong ô thì giá tạm ẩn để khỏi che bảng thông tin.",
      "Không thấy giá: bật khung gỡ lỗi ở trang Chữ và màu để xem tool đọc được mấy món.",
      "Plugin này chỉ đọc bộ nhớ của game.")),
    ("link", "Flame Link", "Báo khi trong map mà không có Flame Link, và ngắm vào squire giúp bạn.",
     ("Bật plugin, bấm ô Phím Flame Link rồi nhấn đúng phím hay nút chuột của chiêu đó trong game.",
      "Vào map mà chưa link, hoặc đang chơi thì mất link, trong game hiện một thông báo nhỏ. Có link thì chữ tự tắt.",
      "Bấm Flame Link như bình thường, không cần trỏ trúng: chuột tự nhảy vào squire, link, rồi về chỗ cũ."),
     ("Chỉ báo trong map. Thị trấn và hideout thì không báo.",
      "Chuột không nhảy vào squire: tự trỏ và link vào nó một lần để tool nhớ.",
      "Đang có link mà vẫn báo mất: bật Khung gỡ lỗi rồi chụp màn hình để xem tên hiệu ứng.",
      "Đang mở bảng lớn hay gõ chat thì tool không ngắm. Chơi party có squire của người khác thì tool chọn squire gần bạn nhất.",
      "Phần ngắm tự di chuột và bấm lại phím thay bạn. Việc này có thể trái luật của game và làm tài khoản bị khóa.")),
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
    return {**p, "nhat_dung": ("nhấn %s để bật, nhấn lần nữa để tắt" if n["bat_tat"] else "giữ %s, thả ra là dừng") % n["giu"], "nhat_them": n["them"], "guong_ok": "Ctrl+Shift+F8", "guong_ko": "Ctrl+Shift+F7"}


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
