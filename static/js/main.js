// ==========================================
// GIẢ LẬP DỮ LIỆU SẢN PHẨM & GIỎ HÀNG BAN ĐẦU
// ==========================================
let categories = [
  { slug: 'electronics', name: 'Điện tử' },
  { slug: 'food', name: 'Thực phẩm' },
  { slug: 'fashion', name: 'Thời trang' },
  { slug: 'home', name: 'Nhà cửa' }
];
let currentPage = 1;
const ITEMS_PER_PAGE = 12;
let currentFilteredProducts = []; // lưu lại mảng đang hiển thị để dùng khi đổi trang

let products = [
  { id: 1, name: 'Điện thoại thông minh Samsung Galaxy S26', category: 'electronics', price: 19900000, emoji: '📱', shop: 'Samsung Official', sold: 45 },
  { id: 2, name: 'Tai nghe chụp tai chống ồn Sony WH-1000XM5', category: 'electronics', price: 6500000, emoji: '🎧', shop: 'Sony Store', sold: 28 },
  { id: 3, name: 'Combo Rau củ quả hữu cơ xanh sạch 3kg', category: 'food', price: 120000, emoji: '🥦', shop: 'Nông trại Đà Lạt', sold: 154 }
];
const SELLER_CITY = 'hcm'; // mặc định HCM

let currentShippingFee = 25000; // biến global lưu phí ship hiện tại
let voucherPreview = null;

let cart = [];
// Phase 2: selection checkout — Set các ProductId được tick (mặc định chọn tất cả).
let selectedCartIds = new Set();
// Giữ các ProductId user đã bỏ chọn để không tự tick lại khi reload giỏ.
let daBoChonIds = new Set();
// Backend chỉ hỗ trợ các phương thức này (DonHangBus.PHUONG_THUC_HOP_LE).
// Card = thẻ ngân hàng do VNPay hosted (VNBANK / INTCARD). Không dùng VNPay QR.
const CAC_PHUONG_THUC_HO_TRO = ['COD', 'Bank', 'Momo', 'Card'];
let currentUser = null;
let orders = [];
let sellers = [];
// ==========================================
// GIỮ ĐĂNG NHẬP SAU KHI F5 (REFRESH TRANG)
// ==========================================

function luuDangNhap(user) {
  localStorage.setItem('pobby_user', JSON.stringify(user));
}

function xoaDangNhap() {
  localStorage.removeItem('pobby_user');
}

async function khoiPhucDangNhap() {
  const saved = localStorage.getItem('pobby_user');
  if (!saved) return;

  try {
    currentUser = JSON.parse(saved);

    // ✅ Hỏi server phiên hiện tại (FR-009): hợp lệ + trạng thái tài khoản
    const res    = await fetch('/api/phien');
    const result = await res.json();
    if (!result.status || (result.data && result.data.trang_thai === 'banned')) {
      showToast('🔒 ' + (result.message || 'Phiên đăng nhập đã hết hạn!'));
      xoaDangNhap();
      sessionStorage.removeItem('pobby_redirect');
      currentUser = null;
      return;
    }

    // ✅ Vai trò LẤY TỪ SERVER (012 FR-007: không tin dữ liệu role trong localStorage)
    if (result.data) currentUser = { ...currentUser, ...result.data };
    luuDangNhap(currentUser);

    // ✅ Đọc + xóa đích điều hướng tạm sau reload (012 FR-004); không có thì mặc định
    const dichDieuHuong = sessionStorage.getItem('pobby_redirect');
    sessionStorage.removeItem('pobby_redirect');

    updateHeaderForUser();
    await loadCartFromServer();
    await taiThongBao(); // Phase 3: nap thong bao da luu sau dang nhap lai

    if ((currentUser.ma_nhom_quyen || currentUser.Role_id) === 3) {
      await loadSellerStore();
    }
    hienThiGiaoDienTheoVaiTro(dichDieuHuong);

  } catch (e) {
    console.error('Lỗi khôi phục đăng nhập:', e);
    xoaDangNhap();
    sessionStorage.removeItem('pobby_redirect');
    currentUser = null;
  }
}

// ==========================================
// 1. CHUYỂN ĐỔI VIEW & ĐIỀU HƯỚNG
// ==========================================
// Hiển thị giao diện theo vai trò (009 US1). Tham số `dich` ∈ {admin, seller, user}
// để ép đích sau đăng nhập/reload (012 US1/US3); không truyền → suy ra từ vai trò.
function hienThiGiaoDienTheoVaiTro(dich) {
  const maQuyen = currentUser ? (currentUser.ma_nhom_quyen || currentUser.Role_id) : 4;
  const laQuanTri = (maQuyen === 1 || maQuyen === 2);
  const laSeller  = (maQuyen === 3);

  // Suy đích mặc định từ vai trò khi không được ép đích
  if (!dich) {
    if (laQuanTri) dich = 'admin';
    else if (laSeller && currentUser && currentUser.store) dich = 'seller';
    else dich = 'user';
  }
  // An toàn: đích 'seller' chỉ hợp lệ với Seller thật sự
  if (dich === 'seller' && !laSeller) dich = 'user';

  document.getElementById('userInterface').style.display   = (dich === 'user')   ? 'block' : 'none';
  document.getElementById('adminInterface').style.display  = (dich === 'admin')  ? 'block' : 'none';
  document.getElementById('sellerDashboard').style.display = (dich === 'seller') ? 'block' : 'none';

  if (dich === 'seller') {
    switchSellerTab('overview');
  } else if (dich === 'admin') {
    renderAdminMenuTheoVaiTro();
  }
}

// Menu khu quản trị theo vai trò (009 US2/US3): Admin 2 mục, Quản lý 3 mục
function renderAdminMenuTheoVaiTro() {
  const maQuyen = currentUser ? (currentUser.ma_nhom_quyen || currentUser.Role_id) : 4;
  const laAdmin = maQuyen === 1 || currentUser?.role === 'Admin';
  const laQuanLy = maQuyen === 2 || currentUser?.role === 'Quản lý';
  const btnThem = document.getElementById('btnThemQuanLy');
if (btnThem) btnThem.style.display = laAdmin ? '' : 'none';

  const menu = {
    categories: laQuanLy,          // Quản lý: Quản lý danh mục
    sellers:    laQuanLy,          // Quản lý: Duyệt người bán hàng
    users:      laQuanLy || laAdmin, // cả hai: Danh sách tài khoản (015 FR-005 gộp bảng)
  };
  for (const [tab, hien] of Object.entries(menu)) {
    const el = document.getElementById(`menu-${tab}`);
    if (el) el.style.display = hien ? 'block' : 'none';
  }

  // Chọn pane mặc định theo vai trò (không mở tab đã bị cắt)
  const tabMacDinh = laAdmin ? 'users' : (laQuanLy ? 'categories' : null);
  if (tabMacDinh) {
    switchAdminTab(tabMacDinh);
  }
}

// Seller mở Kênh Người Bán (thay cho switchViewMode('seller'))
function showSellerDashboard() {
  if (!currentUser) return;
  const maQuyen = currentUser.ma_nhom_quyen || currentUser.Role_id;
  if (maQuyen !== 3 && currentUser.role !== 'Seller') {
    showToast('🚫 Bạn không có quyền truy cập kênh người bán!');
    return;
  }
  document.getElementById('userInterface').style.display   = 'none';
  document.getElementById('adminInterface').style.display  = 'none';
  document.getElementById('sellerDashboard').style.display = 'block';
  switchSellerTab('overview');
}

async function switchSellerTab(tabName) {
  // Tắt hết trạng thái active của menu bên trái
  document.querySelectorAll('#sellerDashboard .admin-menu-item').forEach(el => el.classList.remove('active'));
  // Ẩn hết các nội dung (pane) bên phải
  document.querySelectorAll('#sellerDashboard .admin-pane').forEach(el => el.style.display = 'none');

  // Bật menu và nội dung tương ứng
  const menuItem = document.getElementById(`smenu-${tabName}`);
  if (menuItem) menuItem.classList.add('active');

  const paneItem = document.getElementById(`spane-${tabName}`);
  if (paneItem) paneItem.style.display = 'block';

  // Nơi đây sau này chúng ta sẽ gọi API tương ứng
  if (tabName === 'overview') {
    await renderSellerOverview();
  } else if (tabName === 'products') {
    await renderSellerProducts();
  } else if (tabName === 'vouchers') {
    await renderSellerVouchers();
  } else if (tabName === 'nhaphang') {
    await renderSellerNhapHang();
    await renderLichSuNhapHang();
    // Phase 4: mo tab Nhap hang luon co san it nhat 1 dong phieu nhap.
    if (!document.querySelector('.phieu-nhap-row')) themDongNhap();
  } else if (tabName === 'orders') {
    await renderSellerOrders();
  } else if (tabName === 'shop') {
    await renderTrangShop();
  } else if (tabName === 'gia') {
    await renderGiaBan();
  }
}

async function renderSellerOrders() {
  const storeId = currentUser?.store?.store_id;
  const tbody   = document.getElementById('tblSellerOrdersBody');

  if (!storeId) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; color:var(--text-muted);">
      Không tìm thấy gian hàng!
    </td></tr>`;
    return;
  }

  tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:20px; color:var(--text-muted);">
    ⏳ Đang tải...
  </td></tr>`;

  try {
    const res    = await fetch(`/api/don-hang/cua-seller/${storeId}`);
    const result = await res.json();

    if (!result.status || !result.data.length) {
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; color:var(--text-muted);">
        Chưa có đơn hàng nào cho gian hàng này
      </td></tr>`;
      return;
    }

    const statusMap = {
      'Pending'  : { label: 'Chờ duyệt',   cls: 'status-pending'   },
      'Confirmed': { label: 'Đã xác nhận', cls: 'status-confirmed' },
      'Shipping' : { label: 'Đang giao',   cls: 'status-shipping'  },
      'Completed': { label: 'Hoàn thành',  cls: 'status-done'      },
      'Cancelled': { label: 'Đã hủy',      cls: 'status-cancelled' },
    };

    tbody.innerHTML = result.data.map(o => {
      const s = statusMap[o.Status] || { label: o.Status, cls: '' };
      const itemSummary = (o.Items || [])
        .map(i => `${escHtml(i.Emoji || '📦')} ${escHtml(i.ProductName)} x${i.Quantity}`)
        .join('<br>');
      const createdAt = o.CreatedAt
        ? new Date(o.CreatedAt).toLocaleDateString('vi-VN', {
            day: '2-digit', month: '2-digit', year: 'numeric',
            hour: '2-digit', minute: '2-digit'
          })
        : '—';

      // Nút thao tác theo từng trạng thái
      let actionBtn = `<span style="font-size:12px; color:var(--text-muted);">—</span>`;

      if (o.Status === 'Pending') {
        actionBtn = `
          <button class="admin-action-btn btn-confirm"
            onclick="sellerCapNhatDon(${o.OrderId}, 'Confirmed')">
            ✅ Xác nhận
          </button>`;
      } else if (o.Status === 'Confirmed') {
        actionBtn = `
          <button class="admin-action-btn btn-confirm"
            onclick="sellerCapNhatDon(${o.OrderId}, 'Shipping')">
            🚚 Giao hàng
          </button>`;
      } else if (o.Status === 'Shipping') {
        actionBtn = `
          <button class="admin-action-btn btn-confirm"
            onclick="sellerCapNhatDon(${o.OrderId}, 'Completed')">
            🏁 Hoàn thành
          </button>`;
      }

      return `
        <tr>
          <td style="font-weight:700; color:var(--text-muted);">#${o.OrderId}</td>
          <td>
            <div style="font-weight:600;">${escHtml(o.ReceiverName)}</div>
            <div style="font-size:11px; color:var(--text-muted);">📞 ${escHtml(o.ReceiverPhone)}</div>
            <div style="font-size:11px; color:var(--text-muted);">👤 ${escHtml(o.CustomerName || '—')}</div>
          </td>
          <td style="font-size:12px; max-width:180px;">${itemSummary || '—'}</td>
          <td style="font-weight:700; color:var(--red);">
            ${Number(o.TotalAmount).toLocaleString('vi-VN')}đ
            <div style="font-size:11px; color:var(--text-muted); font-weight:400;">
              Ship: ${Number(o.ShippingFee || 0).toLocaleString('vi-VN')}đ
            </div>
          </td>
          <td><span class="badge-status ${s.cls}">${s.label}</span></td>
          <td style="font-size:12px; color:var(--text-muted);">${createdAt}</td>
          <td>${actionBtn}</td>
        </tr>
      `;
    }).join('');

  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; color:var(--red);">
      ❌ Lỗi tải dữ liệu
    </td></tr>`;
    console.error('Lỗi renderSellerOrders:', e);
  }
}

// Hàm xử lý cập nhật trạng thái từ phía Seller
sellerCapNhatDon = async function (orderId, newStatus) {
  const labelMap = {
    Confirmed: 'Xác nhận đơn hàng',
    Shipping : 'Chuyển sang Đang giao',
    Completed: 'Hoàn thành đơn hàng',
    Cancelled: 'HỦY đơn hàng',
  };
  const label = labelMap[newStatus] || newStatus;
  if (!confirm(`${label} #${orderId}?`)) return;

  try {
    const res = await fetch(`/api/seller/don-hang/${orderId}/trang-thai`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: newStatus })
    });
    const result = await res.json();
    showToast((result.status ? '✅ ' : '❌ ') + (result.message || ''));
    if (result.status) renderSellerOrders();
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
};
async function renderSellerOverview() {
  const container = document.getElementById('sellerOverviewContent');
  const store = currentUser?.store;

  if (!store) {
    container.innerHTML = `
      <div class="empty-state">
        <div class="icon">🏪</div>
        <p>Không tìm thấy thông tin gian hàng!</p>
      </div>`;
    return;
  }

  container.innerHTML = `<div style="text-align:center; padding:20px; color:var(--text-muted);">Đang tải...</div>`;

  try {
    // Lấy sản phẩm của store
    const res    = await fetch(`/api/products/store/${store.store_id}`);
    const result = await res.json();
    const prods  = result.status ? result.data : [];

    // Tính toán số liệu từ dữ liệu sản phẩm
    const tongSanPham  = prods.length;
    const sapHetHang   = prods.filter(p => (p.quantity || 0) <= 5).length;
    const tongDoanhThu = prods.reduce((sum, p) => sum + (p.price * (p.sold || 0)), 0);
    const topProducts  = [...prods].sort((a, b) => (b.sold || 0) - (a.sold || 0)).slice(0, 5);

    container.innerHTML = `
      <!-- Thông tin gian hàng -->
      <div class="admin-card" style="display:flex; align-items:center; gap:20px; background: linear-gradient(135deg, var(--primary-dark), var(--primary)); color:white;">
        <div style="width:64px; height:64px; border-radius:14px; background:rgba(255,255,255,0.2);
                    display:flex; align-items:center; justify-content:center; font-size:30px; flex-shrink:0;">
          🏪
        </div>
        <div>
          <div style="font-size:20px; font-weight:800; margin-bottom:4px;">${escHtml(store.store_name || 'Gian hàng của tôi')}</div>
          <div style="opacity:0.8; font-size:13px;">📍 ${escHtml(store.address || 'Chưa cập nhật địa chỉ')}</div>
          <div style="margin-top:8px;">
            <span style="background:rgba(255,255,255,0.2); padding:3px 10px; border-radius:99px; font-size:12px; font-weight:700;">
              ✅ Đang hoạt động
            </span>
          </div>
        </div>
      </div>

      <!-- Thống kê nhanh -->
      <div class="stats-grid" style="margin-bottom:24px;">
        <div class="stat-box">
          <div style="font-size:13px; color:var(--text-secondary);">Tổng sản phẩm</div>
          <div class="stat-val">${tongSanPham}</div>
        </div>
        <div class="stat-box">
          <div style="font-size:13px; color:var(--text-secondary);">Sắp hết hàng</div>
          <div class="stat-val" style="color:${sapHetHang > 0 ? 'var(--red)' : 'var(--green)'};">
            ${sapHetHang}
          </div>
        </div>
        <div class="stat-box">
          <div style="font-size:13px; color:var(--text-secondary);">Tổng đã bán</div>
          <div class="stat-val">${prods.reduce((s, p) => s + (p.sold || 0), 0)}</div>
        </div>
        <div class="stat-box">
          <div style="font-size:13px; color:var(--text-secondary);">Doanh thu ước tính</div>
          <div class="stat-val" style="font-size:16px;">
            ${tongDoanhThu.toLocaleString('vi-VN')}đ
          </div>
        </div>
      </div>

      <!-- Sản phẩm bán chạy -->
      <div class="admin-card">
        <h3 style="margin-bottom:14px;">🔥 Sản phẩm bán chạy nhất</h3>

        ${topProducts.length === 0
          ? `<div class="empty-state"><div class="icon">📦</div><p>Chưa có sản phẩm nào</p></div>`
          : topProducts.map((p, i) => `
            <div style="
                display:flex;
                align-items:center;
                gap:12px;
                padding:10px 0;
                border-bottom:1px solid var(--border);
            ">

              <div style="
                  width:28px;
                  height:28px;
                  border-radius:50%;
                  background:var(--primary-light);
                  color:var(--primary);
                  display:flex;
                  align-items:center;
                  justify-content:center;
                  font-weight:800;
                  font-size:13px;
                  flex-shrink:0;
              ">
                ${i + 1}
              </div>

              <div style="width:60px;height:60px;flex-shrink:0;">
                ${
                  p.image_url
                    ? `<img src="/static/${escHtml(p.image_url)}"
                          alt="${escHtml(p.name)}"
                          style="
                            width:60px;
                            height:60px;
                            object-fit:cover;
                            border-radius:8px;
                            border:1px solid #ddd;
                          ">`
                    : `<span style="font-size:32px;">${escHtml(p.emoji || '📦')}</span>`
                }
              </div>

              <div style="flex:1; min-width:0;">
                <div style="
                    font-weight:600;
                    font-size:14px;
                    white-space:nowrap;
                    overflow:hidden;
                    text-overflow:ellipsis;
                ">
                  ${escHtml(p.name)}
                </div>

                <div style="
                    font-size:12px;
                    color:var(--text-secondary);
                ">
                  Đã bán: <b>${p.sold || 0}</b> · Còn: <b>${p.quantity || 0}</b>
                </div>
              </div>

              <div style="
                  font-weight:700;
                  color:var(--red);
                  font-size:14px;
                  flex-shrink:0;
              ">
                ${Number(p.price).toLocaleString('vi-VN')}đ
              </div>

            </div>
          `).join('')
        }
      </div>

      <!-- Cảnh báo hàng sắp hết -->
      ${sapHetHang > 0 ? `
        <div class="admin-card" style="border-left: 4px solid var(--red);">
          <h3 style="color:var(--red); margin-bottom:10px;">⚠️ Cảnh báo tồn kho thấp</h3>
          ${prods.filter(p => (p.quantity || 0) <= 5).map(p => `
            <div style="display:flex; justify-content:space-between; align-items:center;
                        padding:8px 0; border-bottom:1px solid var(--border); font-size:13px;">
              <span>${escHtml(p.emoji || '📦')} ${escHtml(p.name)}</span>
              <span style="color:var(--red); font-weight:700;">
                Còn ${p.quantity || 0} sản phẩm
              </span>
            </div>
          `).join('')}
        </div>
      ` : ''}
    `;

  } catch (e) {
    container.innerHTML = `
      <div class="empty-state">
        <div class="icon">❌</div>
        <p>Lỗi tải dữ liệu tổng quan!</p>
      </div>`;
    console.error('Lỗi renderSellerOverview:', e);
  }
}
// ============================================================
// PHASE 4 — khoa Gia/Ton kho khi Seller SUA san pham (My Products chi
// sua Ten/Danh muc/Emoji/Thuong hieu/Mo ta; Gia o tab Gia, Ton o tab Nhap)
// ============================================================
function khoaGiaTonKhoSellerMode(bat) {
  ['prodOldPrice', 'prodDiscount', 'prodPrice', 'prodStock'].forEach((id) => {
    const el = document.getElementById(id);
    if (el) { el.disabled = !!bat; el.style.opacity = bat ? '0.55' : ''; }
  });
  if (bat) {
    ['feeGocBox', 'feeBreakdownBox'].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.style.display = 'none';
    });
  }
  const note = document.getElementById('sellerPriceNote');
  if (note) note.style.display = bat ? 'block' : 'none';
}

// ==========================================\n// 2. API: ĐĂNG NHẬP, ĐĂNG KÝ & QUẢN LÝ TÀI KHOẢN
// ==========================================
function switchAuthForm(form) {
  document.getElementById('tabLogin').classList.toggle('active', form === 'login');
  document.getElementById('tabRegister').classList.toggle('active', form === 'register');
  document.getElementById('formLogin').classList.toggle('active', form === 'login');
  document.getElementById('formRegister').classList.toggle('active', form === 'register');
}

function openAuthModal() { document.getElementById('authModal').classList.add('show'); }
function closeModal(id) { document.getElementById(id).classList.remove('show'); }

// HÀM XỬ LÝ ĐĂNG NHẬP
// Thay thế toàn bộ hàm handleLogin cũ bằng hàm này
async function handleLogin(e) {
  e.preventDefault();
  const tendangnhap = document.getElementById('loginUsername').value.trim();
  const mat_khau = document.getElementById('loginPass').value;

  try {
    const response = await fetch('/api/dang-nhap', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ tendangnhap, mat_khau })
    });

    const result = await response.json();
    console.log("Backend trả về:", result);

    if (result.status === true) {
      currentUser = result.data;
      luuDangNhap(currentUser);

      closeModal('authModal');
      showToast(`🎉 ${result.message}`);
      updateHeaderForUser();
      await loadCartFromServer();

      // 012 US1 (FR-001/FR-002): quyết định đích điều hướng theo vai trò rồi reload
      const maQuyen = currentUser.ma_nhom_quyen || currentUser.Role_id;
      let dichDieuHuong = 'user';
      if (maQuyen === 1 || maQuyen === 2) {
        dichDieuHuong = 'admin';               // Admin / Quản lý → khu quản trị
      } else if (maQuyen === 3) {
        await loadSellerStore();               // Seller: có gian hàng → kênh bán; chưa có → mua sắm
        dichDieuHuong = currentUser.store ? 'seller' : 'user';
      }
      sessionStorage.setItem('pobby_redirect', dichDieuHuong);
      console.log('Điều hướng sau đăng nhập:', dichDieuHuong);
      location.reload();
      return;

    } else {
      // ✅ Thêm else này — hiện lỗi khi sai tài khoản/mật khẩu
      showToast('❌ ' + result.message);
    }

  } catch (error) {
    console.error(error);
    showToast('❌ Lỗi kết nối máy chủ!');
  }
}

function capNhatNutHienMatKhau() {
  const input = document.getElementById('loginPass');
  const toggle = document.getElementById('toggleLoginPassword');

  if (!input || !toggle) return;

  const coKyTu = input.value.length > 0;
  toggle.style.display = coKyTu ? 'flex' : 'none';

  if (!coKyTu) {
    input.type = 'password';
    toggle.setAttribute('aria-label', 'Hiện mật khẩu');
    toggle.setAttribute('title', 'Hiện mật khẩu');
  }
}

function khoiTaoNutHienMatKhau() {
  const input = document.getElementById('loginPass');
  const toggle = document.getElementById('toggleLoginPassword');

  if (!input || !toggle) return;

  input.addEventListener('input', capNhatNutHienMatKhau);

  toggle.addEventListener('click', () => {
    const dangHien = input.type === 'text';

    input.type = dangHien ? 'password' : 'text';
    toggle.setAttribute(
      'aria-label',
      dangHien ? 'Hiện mật khẩu' : 'Ẩn mật khẩu'
    );
    toggle.setAttribute(
      'title',
      dangHien ? 'Hiện mật khẩu' : 'Ẩn mật khẩu'
    );

    capNhatNutHienMatKhau();
  });

  capNhatNutHienMatKhau();
}

khoiTaoNutHienMatKhau();

async function loadSellerStore() {
  try {
    const res    = await fetch(`/api/stores/by-user/${currentUser.ma_user}`);
    const result = await res.json();

    if (result.status) {
      currentUser.store = result.data;
      console.log("Store của Seller:", currentUser.store);
    } else {
      // Có quyền Seller nhưng chưa có Store → thông báo
      currentUser.store = null;
      showToast('⚠️ Tài khoản chưa có gian hàng, vui lòng liên hệ Admin!');
    }
  } catch (e) {
    console.error("Lỗi load store:", e);
    currentUser.store = null;
  }
}

async function handleRegister(e) {
  e.preventDefault();
  const ten_user    = document.getElementById('regName').value.trim();
  const tendangnhap = document.getElementById('regUsername').value.trim();
  const sdt         = document.getElementById('regPhone').value.trim();
  const mat_khau    = document.getElementById('regPass').value;

  // Validate cơ bản
  if (!ten_user || !tendangnhap || !mat_khau) {
    showToast('⚠️ Vui lòng điền đầy đủ thông tin bắt buộc!');
    return;
  }
  if (ten_user.length > 100) {
    showToast('⚠️ Họ tên quá dài, tối đa 100 ký tự!');
    return;
  }
  if (mat_khau.length < 6) {
    showToast('⚠️ Mật khẩu phải có ít nhất 6 ký tự!');
    return;
  }
  if (sdt && !/^0\d{9}$/.test(sdt)) {
    showToast('⚠️ Số điện thoại không hợp lệ! (VD: 0912345678)');
    return;
  }

  try {
    const response = await fetch('/api/dang-ky', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ten_user, tendangnhap, sdt, mat_khau })
    });

    const result = await response.json();

    if (result.status === true) {
      showToast('🎉 ' + (result.message || 'Đăng ký thành công! Vui lòng đăng nhập.'));

      // Reset form đăng ký
      document.getElementById('formRegister').reset();

      // Chuyển sang tab đăng nhập, điền sẵn tên đăng nhập vừa tạo
      switchAuthForm('login');
      document.getElementById('loginUsername').value = tendangnhap;
      document.getElementById('loginPass').value = '';

    } else {
      showToast('❌ ' + (result.message || 'Đăng ký thất bại!'));
    }

  } catch (error) {
    console.error(error);
    showToast('❌ Lỗi kết nối máy chủ!');
  }
}
// HÀM MỞ BẢNG THÔNG TIN CÁ NHÂN (Cho phép chỉnh sửa)
// HÀM MỞ BẢNG THÔNG TIN CÁ NHÂN (Cho phép chỉnh sửa)
async function openProfileModal() {
  if(!currentUser) return;

  let ten_user = currentUser.ten_user || currentUser.FullName || "";
  let sdt = currentUser.sdt || currentUser.Phone || "";
  let dia_chi = currentUser.dia_chi || currentUser.Address || "";
  let cmnd = currentUser.cmnd || currentUser.NationalId || "";
  let ma_nhom_quyen = currentUser.ma_nhom_quyen || currentUser.Role_id;

  let role = "Khách hàng";
  if (ma_nhom_quyen === 1) role = "Quản trị viên (Admin)";
  else if (ma_nhom_quyen === 3) role = "Đối tác Bán hàng";
  else if (ma_nhom_quyen === 2) role = "Quản lý";
  else if (currentUser.ten_nhom_quyen) role = currentUser.ten_nhom_quyen;

  document.getElementById('profileInfoRows').innerHTML = `
    <div style="margin-bottom: 12px;">👑 <b>Vai trò:</b> <span class="badge-status status-confirmed">${role}</span></div>

    <div class="form-group">
      <label>Họ và tên</label>
      <input type="text" id="editName" value="${escHtml(ten_user)}" placeholder="Nhập họ tên..." oninput="kiemTraThayDoiProfile()">
    </div>
    <div class="form-group">
      <label>Số điện thoại</label>
      <input type="tel" id="editPhone" value="${escHtml(sdt === 'Chưa có SĐT' ? '' : sdt)}" placeholder="Nhập SĐT..." oninput="kiemTraThayDoiProfile()">
    </div>
    <div class="form-group">
      <label>Địa chỉ (số nhà, tên đường) *</label>
      <input type="text" id="editStreet" maxlength="200" placeholder="VD: 12 Nguyễn Huệ" oninput="kiemTraThayDoiProfile()">
    </div>
    <div class="form-group">
      <label>Tỉnh / Thành phố *</label>
      <select id="editProvince" onchange="doiTinhProfile()"
        style="padding:10px; border:1px solid var(--border); border-radius:8px; width:100%; font-family:inherit;">
        <option value="">-- Chọn tỉnh/thành phố --</option>
      </select>
    </div>
    <div class="form-group">
      <label>Phường / Xã *</label>
      <select id="editWard" disabled onchange="kiemTraThayDoiProfile()"
        style="padding:10px; border:1px solid var(--border); border-radius:8px; width:100%; font-family:inherit;">
        <option value="">-- Chọn phường/xã --</option>
      </select>
    </div>
    <div class="form-group">
      <label>Số CMND/CCCD</label>
      <input type="text" id="editCmnd" value="${escHtml(cmnd === 'Chưa cập nhật CMND' ? '' : cmnd)}" placeholder="Nhập số CMND/CCCD..." inputmode="numeric" maxlength="12" pattern="[0-9]{9}|[0-9]{12}" oninput="kiemTraThayDoiProfile()">
    </div>

    <button class="btn-submit" id="btnSaveProfile" style="background: var(--green); width: 100%; margin-top: 10px;" onclick="updateUserProfile()" disabled>💾 Lưu cập nhật thông tin</button>
  `;


// Phase 1 (Task 5): ghi nhớ giá trị gốc + khóa nút Lưu khi chưa có thay đổi
    const diaChiGoc = (dia_chi === 'Chưa có địa chỉ' ? '' : (dia_chi || '')).trim();
  const dc = tachDiaChi(diaChiGoc);
  document.getElementById('editStreet').value = dc.street;
  await napTinh('editProvince', 'editWard', dc.province);
  if (dc.province) await napPhuong('editProvince', 'editWard', dc.ward);

  profileGoc = {
    ten_user: (ten_user || '').trim(),
    sdt: (sdt === 'Chưa có SĐT' ? '' : (sdt || '')).trim(),
    dia_chi: dc.province ? layDiaChiProfile() : diaChiGoc,
    cmnd: (cmnd === 'Chưa cập nhật CMND' ? '' : (cmnd || '')).trim(),
  };
  kiemTraThayDoiProfile();

  // Kiểm tra xem user có ít nhất 1 quyền "xem" hay không
  // → quyết định hiện/ẩn nút "Vào khu vực Quản trị hệ thống"
  await checkAdminAccessButton(ma_nhom_quyen);

  document.getElementById('profileModal').classList.add('show');
}

// Kiểm tra quyền truy cập khu vực Admin dựa trên vai trò chuẩn (Admin=1, Quản lý=2)
function checkAdminAccessButton(ma_nhom_quyen) {
  const btn = document.getElementById('btnGoAdminFromProfile');
  if (!btn) return;

  const laQuanTri = ma_nhom_quyen === 1 || ma_nhom_quyen === 2;
  btn.style.display = laQuanTri ? 'block' : 'none';
}

// Admin/Quản lý có toàn quyền truy cập các phân hệ quản trị
function hasPermission(tabName, action = 'xem') {
  return true;
}

function switchAdminTab(tabName) {
  // Kiểm tra quyền XEM trước khi cho vào
  if (!hasPermission(tabName, 'xem')) {
    showToast(`🚫 Bạn không có quyền xem mục này!`);
    return;
  }

  // Tắt tất cả menu active
  document.querySelectorAll('#adminInterface .admin-menu-item')
    .forEach(el => el.classList.remove('active'));

  // Ẩn tất cả pane
  document.querySelectorAll('#adminInterface .admin-pane')
    .forEach(el => el.style.display = 'none');

  // Bật menu đang chọn
  const menuEl = document.getElementById(`menu-${tabName}`);
  if (menuEl) menuEl.classList.add('active');

  // Hiện pane đang chọn
  const paneEl = document.getElementById(`pane-${tabName}`);
  if (paneEl) paneEl.style.display = 'block';

  // Gọi hàm load dữ liệu tương ứng (009: bỏ các tab đã cắt)
  if (tabName === 'categories')  renderAdminCategories();
  if (tabName === 'sellers')     renderAdminSellers();
  if (tabName === 'users') {
  renderUserRoleFilter();
  renderAdminUsers();
}
}

// Phase 1 (Task 5): bật nút Lưu khi có thay đổi, tự khóa lại khi hoàn tác
let profileGoc = null;

function kiemTraThayDoiProfile() {
  const btn = document.getElementById('btnSaveProfile');
  if (!btn) return;
  const hienTai = {
    ten_user: (document.getElementById('editName')?.value || '').trim(),
    sdt: (document.getElementById('editPhone')?.value || '').trim(),
        dia_chi: layDiaChiProfile(),
    cmnd: (document.getElementById('editCmnd')?.value || '').trim(),
  };
  const goc = profileGoc || hienTai;
  const coThayDoi = Object.keys(hienTai).some(k => hienTai[k] !== goc[k]);
  btn.disabled = !coThayDoi;
}

// GỬI DỮ LIỆU CẬP NHẬT LÊN SERVER
async function updateUserProfile() {
  const newName = document.getElementById('editName').value.trim();
  const newPhone = document.getElementById('editPhone').value.trim();
  const street = document.getElementById('editStreet').value.trim();
  const newAddress = layDiaChiProfile();
  const newCmnd = document.getElementById('editCmnd').value.trim();

  if(!newName) { showToast("⚠️ Họ tên không được để trống!"); return; }
  if(newName.length > 100) { showToast("⚠️ Họ tên quá dài, tối đa 100 ký tự!"); return; }
  if(newPhone && !/^0\d{9}$/.test(newPhone)) {
    showToast("⚠️ Số điện thoại không hợp lệ! (VD: 0912345678)"); return;
  }
  if (!street) { showToast("⚠️ Vui lòng nhập số nhà, tên đường!"); return; }
  if (!tenDaChon('editProvince')) { showToast("⚠️ Vui lòng chọn Tỉnh/Thành phố!"); return; }
  if (!tenDaChon('editWard')) { showToast("⚠️ Vui lòng chọn Phường/Xã!"); return; }
  if (newAddress.length > 255) { showToast("⚠️ Địa chỉ quá dài, tối đa 255 ký tự!"); return; }
  if(newCmnd && !/^(?:\d{9}|\d{12})$/.test(newCmnd)) {
    showToast("⚠️ CMND/CCCD phải gồm đúng 9 hoặc 12 chữ số!"); return;
  }

  try {
    const response = await fetch('/api/cap-nhat-profile', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        ma_user: currentUser.ma_user || currentUser.UserId,
        ten_user: newName,
        sdt: newPhone,
        dia_chi: newAddress,
        cmnd: newCmnd
      })
    });

    const result = await response.json();
    if(result.status == true) {
      showToast('✅ ' + result.message);
      currentUser.ten_user = newName;
      currentUser.sdt = newPhone;
      currentUser.dia_chi = newAddress;
      currentUser.cmnd = newCmnd;
      document.getElementById('topbarUserText').innerHTML = `🟢 Xin chào: <b>${escHtml(newName)}</b>`;
      // Phase 1 (Task 5): cập nhật mốc gốc + khóa lại nút Lưu
      profileGoc = { ten_user: newName, sdt: newPhone,
                     dia_chi: newAddress, cmnd: newCmnd };
      kiemTraThayDoiProfile();
    } else {
      showToast('❌ ' + result.message);
    }
  } catch (e) {
    showToast('❌ Lỗi kết nối đến máy chủ Backend!');
  }
}

// ── 005 US5: tab hồ sơ + submit profile/password qua server ──
function switchProfileTab(tab) {
  for (const t of ['info', 'edit', 'security']) {
    document.getElementById(`ptab-${t}`)?.classList.toggle('active', t === tab);
    document.getElementById(`pcontent-${t}`)?.classList.toggle('active', t === tab);
  }
  if (tab === 'edit' && currentUser) {
    const ten = document.getElementById('profTen');
    if (ten && !ten.value) {
      ten.value = currentUser.ten_user || '';
      document.getElementById('profDiaChi').value = currentUser.dia_chi || '';
      document.getElementById('profSdt').value = currentUser.sdt || '';
    }
  }
}

async function handleProfileUpdate(e) {
  e.preventDefault();
  const ten = document.getElementById('profTen').value.trim();
  const diaChi = document.getElementById('profDiaChi').value.trim();
  const sdt = document.getElementById('profSdt').value.trim();
  if (!ten) { showToast('⚠️ Họ tên không được để trống!'); return; }
  try {
    const res = await fetch('/api/cap-nhat-profile', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ten_user: ten, dia_chi: diaChi, sdt })
    });
    const result = await res.json();
    showToast((result.status ? '✅ ' : '❌ ') + result.message);
    if (result.status) {
      currentUser.ten_user = ten;
      currentUser.dia_chi = diaChi;
      currentUser.sdt = sdt;
      switchProfileTab('info');
      openProfileModal();
    }
  } catch (err) {
    showToast('❌ Lỗi kết nối đến máy chủ Backend!');
  }
}

async function handleChangePassword(e) {
  e.preventDefault();
  const cu = document.getElementById('pwCu').value;
  const moi = document.getElementById('pwMoi').value;
  const xacNhanEl = document.getElementById('pwXacNhan');
  const xacNhan = xacNhanEl ? xacNhanEl.value : '';

  if (!cu) { showToast('⚠️ Vui lòng nhập mật khẩu cũ!'); return; }
  if (!moi || moi.length < 6) {
    showToast('⚠️ Mật khẩu mới phải có ít nhất 6 ký tự!'); return;
  }
  if (moi === cu) {
    showToast('⚠️ Mật khẩu mới không được trùng mật khẩu cũ!'); return;
  }
  if (xacNhanEl && moi !== xacNhan) {
    showToast('⚠️ Mật khẩu xác nhận không khớp!'); return;
  }
  try {
    const res = await fetch('/api/doi-mat-khau', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mat_khau_cu: cu, mat_khau_moi: moi })
    });
    const result = await res.json();
    showToast((result.status ? '✅ ' : '❌ ') + result.message);
    if (result.status) {
      document.getElementById('pwCu').value = '';
      document.getElementById('pwMoi').value = '';
      if (xacNhanEl) xacNhanEl.value = '';
      switchProfileTab('info');
    }
  } catch (err) {
    showToast('❌ Lỗi kết nối đến máy chủ Backend!');
  }
}

function goToUser() {
  closeModal('profileModal');
  hienThiGiaoDienTheoVaiTro();
}

// CẬP NHẬT HÀM ĐĂNG XUẤT (012 US2: reload về trang mua sắm chưa đăng nhập)
async function handleLogout() {
  // Xóa phiên phía server trước (fail-safe: lỗi mạng vẫn xóa local khi reload)
  try {
    await fetch('/api/dang-xuat', { method: 'POST' });
  } catch (e) {
    console.error('Lỗi đăng xuất phía server:', e);
  }

  // Xóa sạch dữ liệu phiên cũ ở client
  currentUser = null;
  cart = [];
  xoaDangNhap();
  sessionStorage.removeItem('pobby_redirect');
  closeModal('profileModal');

  // Reload để giao diện tải lại ở trạng thái chưa đăng nhập (FR-003)
  location.reload();
}

// (Phase 1 / Q1) Hàm handleSaveProfile cũ đã bị gỡ: nó trỏ tới các input
// không tồn tại (#profileName/#profileNewPass/#profileConfirmPass) và không
// còn được template gọi. Luồng hồ sơ chính thức là openProfileModal() +
// updateUserProfile() (xem phía trên).
function updateHeaderForUser() {
  if (!currentUser) return;

  // Cập nhật tên và các nút cơ bản
  document.getElementById('topbarUserText').innerHTML = `🟢 <b>${escHtml(currentUser.ten_user || currentUser.FullName)}</b>`;
  document.getElementById('authBtnLabel').textContent = 'Tài khoản';

  // Ẩn nút Đăng nhập, hiện nút User
  document.getElementById('hdrAuthBtn').style.display = 'none';
  document.getElementById('hdrUserBtn').style.display = 'flex';
  document.getElementById('userBtnLabel').textContent = currentUser.ten_user || currentUser.FullName;
  document.getElementById('hdrUserBtn').onclick = openProfileModal;

  // Hiện các nút chức năng mặc định — profile cũ đã gỡ (017 US4)
  document.getElementById('hdrHistoryBtn').style.display = 'flex';
  document.getElementById('hdrNotifBtn').style.display = 'flex';


  // --- PHÂN BIỆT HIỂN THỊ THEO VAI TRÒ CHUẨN (1=Admin, 2=Quản lý, 3=Seller, 4=Customer) ---
  const maQuyen = currentUser.ma_nhom_quyen || currentUser.Role_id;
  const tenVaiTro = currentUser.ten_vai_tro || currentUser.ten_vai_tro_hien_thi;
  const laAdmin = tenVaiTro === 'Admin' || maQuyen === 1;

  // Tab Quản lý tài khoản đã gộp vào menu-users (015 FR-005) — không còn menu-quanly

  if (maQuyen === 1 || maQuyen === 2 || currentUser.role === 'Admin') {
      // 1. Admin/Quản lý -> đã chuyển sang khu quản trị, không hiện nút đăng ký bán
      document.getElementById('hdrRegisterSellerBtn').style.display = 'none';
      document.getElementById('hdrGoSellerBtn').style.display = 'none';
  }
  else if (maQuyen === 3 || currentUser.role === 'Seller') {
      // 2. Seller -> BẬT NÚT KÊNH NGƯỜI BÁN
      document.getElementById('hdrRegisterSellerBtn').style.display = 'none';
      document.getElementById('hdrGoSellerBtn').style.display = 'flex';
  }
  else {
      // 3. Khách hàng thường -> BẬT NÚT ĐĂNG KÝ BÁN
      document.getElementById('hdrGoSellerBtn').style.display = 'none';
      document.getElementById('hdrRegisterSellerBtn').style.display = 'flex';
  }
}

// ==========================================
// 4. CÁC HÀM XỬ LÝ GIAO DIỆN (UI) KHÁC
// ==========================================
function updateCartBadge() {
  const tong = cart.reduce((s, c) => s + (Number(c.Quantity) || Number(c.qty) || 0), 0);
  document.getElementById('cartBadge').textContent = Math.max(0, Math.floor(tong)) || 0;
}

function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg; t.classList.add('show');
  clearTimeout(t._timeoutId);
  t._timeoutId = setTimeout(() => t.classList.remove('show'), 2500);
}

async function initAdminDashboard() {
  try {
    const res    = await fetch('/api/thong-ke/tong-quan');
    const result = await res.json();
    if (!result.status) return;

    const d = result.data;

    // ── Stat boxes ──────────────────────────────────────────
    document.getElementById('statRevenue').textContent =
      Number(d.doanh_thu).toLocaleString('vi-VN') + 'đ';
    document.getElementById('statOrders').textContent  = d.tong_don;
    document.getElementById('statProducts').textContent = d.tong_san_pham;
    document.getElementById('statPending').textContent  = d.cho_duyet;

    // ── Top sản phẩm bán chạy ───────────────────────────────
    const maxSold = Math.max(...d.top_san_pham.map(p => p.sold), 1);
    document.getElementById('bestSellersChart').innerHTML =
      d.top_san_pham.map((p, i) => `
        <div style="display:flex; align-items:center; gap:12px; padding:8px 0;
                    border-bottom:1px solid var(--border);">
          <div style="width:24px; height:24px; border-radius:50%;
                      background:var(--primary-light); color:var(--primary);
                      display:flex; align-items:center; justify-content:center;
                      font-weight:800; font-size:12px; flex-shrink:0;">
            ${i + 1}
          </div>
          <div style="width:40px;height:40px;flex-shrink:0;">
            ${
              p.image_url
                ? `<img src="/static/${escHtml(p.image_url)}"
                      alt="${escHtml(p.name)}"
                      style="
                        width:40px;
                        height:40px;
                        object-fit:cover;
                        border-radius:8px;
                        border:1px solid #ddd;
                      ">`
                : `<span style="font-size:22px;">${escHtml(p.emoji || '📦')}</span>`
            }
          </div>
          <div style="flex:1; min-width:0;">
            <div style="font-weight:600; font-size:13px; white-space:nowrap;
                        overflow:hidden; text-overflow:ellipsis;">${escHtml(p.name)}</div>
            <div style="margin-top:4px; background:var(--bg); border-radius:4px;
                        height:6px; overflow:hidden;">
              <div style="height:100%; background:var(--primary); border-radius:4px;
                          width:${Math.round(p.sold / maxSold * 100)}%;
                          transition: width 0.6s ease;"></div>
            </div>
          </div>
          <div style="text-align:right; flex-shrink:0;">
            <div style="font-weight:700; color:var(--primary);">
              ${p.sold} đã bán
            </div>
            <div style="font-size:11px; color:var(--text-muted);">
              ${Number(p.price).toLocaleString('vi-VN')}đ
            </div>
          </div>
        </div>
      `).join('') || '<div style="color:var(--text-muted); text-align:center;">Chưa có dữ liệu</div>';

    // ── Đơn hàng gần đây ────────────────────────────────────
    const statusMap = {
      'Pending'  : { label: 'Chờ duyệt',   cls: 'status-pending'   },
      'Confirmed': { label: 'Đã xác nhận', cls: 'status-confirmed' },
      'Shipping' : { label: 'Đang giao',   cls: 'status-shipping'  },
      'Completed': { label: 'Hoàn thành',  cls: 'status-done'      },
      'Cancelled': { label: 'Đã hủy',      cls: 'status-cancelled' },
    };

    document.getElementById('tblRecentOrders').innerHTML =
      d.don_gan_day.map(o => {
        const s = statusMap[o.status] || { label: o.status, cls: '' };
        const date = new Date(o.created_at)
          .toLocaleDateString('vi-VN', { day:'2-digit', month:'2-digit', year:'numeric' });
        return `
          <tr>
            <td style="padding:8px; border-bottom:1px solid var(--border);
                       font-weight:700; color:var(--text-muted);">#${o.order_id}</td>
            <td style="padding:8px; border-bottom:1px solid var(--border);">
              <div style="font-weight:600;">${escHtml(o.receiver_name)}</div>
              <div style="font-size:11px; color:var(--text-muted);">${escHtml(o.customer_name)}</div>
            </td>
            <td style="padding:8px; border-bottom:1px solid var(--border);
                       font-weight:700; color:var(--red);">
              ${Number(o.total_amount).toLocaleString('vi-VN')}đ
            </td>
            <td style="padding:8px; border-bottom:1px solid var(--border);">
              <span class="badge-status ${s.cls}">${s.label}</span>
            </td>
            <td style="padding:8px; border-bottom:1px solid var(--border);
                       font-size:12px; color:var(--text-muted);">${date}</td>
          </tr>
        `;
      }).join('') ||
      `<tr><td colspan="5" style="text-align:center; padding:20px;
             color:var(--text-muted);">Chưa có đơn hàng nào</td></tr>`;

    // ── Biểu đồ doanh thu theo tháng ────────────────────────
    await renderRevenueChart();

  } catch (e) {
    console.error('Lỗi load dashboard:', e);
  }
}

async function renderRevenueChart() {
  const res    = await fetch('/api/thong-ke/doanh-thu-theo-thang?year=2026');
  const result = await res.json();
  if (!result.status) return;

  const data   = result.data;
  const maxRev = Math.max(...data.map(d => d.doanh_thu), 1);
  const months = ['T1','T2','T3','T4','T5','T6','T7','T8','T9','T10','T11','T12'];

  // Thêm chart container vào dashboard nếu chưa có
  let chartEl = document.getElementById('revenueChartWrap');
  if (!chartEl) {
    const card = document.createElement('div');
    card.className = 'admin-card';
    card.innerHTML = `
      <h3 style="margin-bottom:16px;">📊 Doanh thu theo tháng (2026)</h3>
      <div id="revenueChartWrap"
           style="display:flex; align-items:flex-end; gap:8px;
                  height:160px; padding-bottom:24px; position:relative;">
      </div>`;
    document.getElementById('pane-dashboard').appendChild(card);
    chartEl = document.getElementById('revenueChartWrap');
  }

  chartEl.innerHTML = data.map((d, i) => {
    const pct    = maxRev > 0 ? Math.round(d.doanh_thu / maxRev * 100) : 0;
    const hasRev = d.doanh_thu > 0;
    return `
      <div style="flex:1; display:flex; flex-direction:column;
                  align-items:center; gap:4px; height:100%; justify-content:flex-end;">
        ${hasRev ? `
          <div style="font-size:9px; color:var(--text-muted); font-weight:600;">
            ${Math.round(d.doanh_thu/1000000)}tr
          </div>` : ''}
        <div style="width:100%; background:${hasRev ? 'var(--primary)' : 'var(--border)'};
                    border-radius:4px 4px 0 0; height:${Math.max(pct, 3)}%;
                    transition: height 0.5s ease; cursor:pointer;"
             title="${months[i]}: ${Number(d.doanh_thu).toLocaleString('vi-VN')}đ (${d.so_don} đơn)">
        </div>
        <div style="font-size:10px; color:var(--text-muted); font-weight:600;
                    position:absolute; bottom:0;">${months[i]}</div>
      </div>
    `;
  }).join('');
}
function applyUserFilters() {
  currentPage=1
  let filtered = [...products]; // products đã là data từ API sau loadProducts()

  // Lọc theo danh mục checkbox
  const checkedCats = [...document.querySelectorAll('#filterCatList input:checked')]
    .map(cb => cb.value);
  if (checkedCats.length > 0) {
    filtered = filtered.filter(p => checkedCats.includes(p.category_name));
  }

  // Lọc theo search text
 const searchText = (document.getElementById('userSearchInput')?.value || '').trim().toLowerCase();
if (searchText) {
  filtered = filtered.filter(p => p.name.toLowerCase().includes(searchText));
}

  // Lọc theo giá (Phase 1: validate khoảng giá, min ≤ max)
  const priceMinRaw = document.getElementById('priceMin')?.dataset.rawValue;
  const priceMaxRaw = document.getElementById('priceMax')?.dataset.rawValue;
  const priceMin = Number(priceMinRaw) || 0;
  const priceMax = (priceMaxRaw === '' || priceMaxRaw === undefined || priceMaxRaw === null)
                     ? Infinity : (Number(priceMaxRaw) || 0);
  if (priceMin <= priceMax && (priceMin > 0 || priceMax !== Infinity)) {
    filtered = filtered.filter(p => p.price >= priceMin && p.price <= priceMax);
  }

  // Lọc theo danh mục dropdown header
  const catSelect = document.getElementById('searchCategorySelect')?.value;
  if (catSelect && catSelect !== 'all') {
    filtered = filtered.filter(p => p.category_name === catSelect);
  }
   const chkInStock = document.getElementById('chkInStock')?.checked;
  if (chkInStock) {
    filtered = filtered.filter(p => (p.quantity || 0) > 0);
  }

  // ✅ Lọc: Đang giảm giá
  const chkOnSale = document.getElementById('chkOnSale')?.checked;
  if (chkOnSale) {
    filtered = filtered.filter(p => p.old_price && Number(p.old_price) > Number(p.price));
  }


  // Sắp xếp
    // Sắp xếp
  const sort = document.getElementById('sortSelect')?.value || 'default';
  if (sort === 'price-asc')  filtered.sort((a, b) => a.price - b.price);
  if (sort === 'price-desc') filtered.sort((a, b) => b.price - a.price);
  // "Nổi bật nhất" = bán chạy nhất; bằng nhau thì sản phẩm mới hơn lên trước
  if (sort === 'default' || sort === 'bestseller') {
    filtered.sort((a, b) => (b.sold || 0) - (a.sold || 0) || b.id - a.id);
  }
  if (sort === 'newest') filtered.sort((a, b) => b.id - a.id);

  renderUserProducts(filtered);
}

async function loadProducts() {
  try {
    const res    = await fetch('/api/products');
    const result = await res.json();
    if (result.status) {
      products = result.data; // Cập nhật biến global
      applyUserFilters();
    }
  } catch (e) {
    console.error('Lỗi load sản phẩm:', e);
  }
}

// ── 005 US1: tìm kiếm server-side (q + category_id) + empty-state ──
async function timKiemSanPhamServer() {
  const input = document.getElementById('userSearchInput');
  const tuKhoa = (input?.value || '').trim();
  const catSelect = document.getElementById('searchCategorySelect')?.value;
  const params = new URLSearchParams();
  if (tuKhoa) params.set('q', tuKhoa);
  if (catSelect && catSelect !== 'all' && !isNaN(Number(catSelect))) {
    params.set('category_id', catSelect);
  }
  // Phase 1: gửi kèm khoảng giá (nếu hợp lệ) để server lọc authoritative
  const minRaw = document.getElementById('priceMin')?.dataset.rawValue;
  const maxRaw = document.getElementById('priceMax')?.dataset.rawValue;
  const giaMin = Number(minRaw) || 0;
  const giaMax = (maxRaw === '' || maxRaw === undefined || maxRaw === null)
                   ? null : (Number(maxRaw) || 0);
  if (giaMin <= 0 && giaMax === null) {
    // không lọc giá
  } else if (giaMin <= (giaMax === null ? Infinity : giaMax)) {
    if (giaMin > 0) params.set('min_price', String(giaMin));
    if (giaMax !== null) params.set('max_price', String(giaMax));
  } else {
    showToast('⚠️ Giá tối thiểu không được lớn hơn giá tối đa!');
    return;
  }
  try {
    const res = await fetch(`/api/products?${params.toString()}`);
    const result = await res.json();
    if (result.status) {
      products = result.data;
      currentPage = 1;
      renderUserProducts(products);
    } else {
      renderUserProducts([]);
    }
  } catch (e) {
    console.error('Lỗi tìm kiếm sản phẩm:', e);
    applyUserFilters();
  }
}

// Cuối file - thay renderUserProducts(products) bằng:
loadCategories();
loadProducts();  // ← Thay dòng này
async function handleSellerRegister(e) {
  e.preventDefault();
  if (!currentUser) { showToast('⚠️ Vui lòng đăng nhập trước!'); return; }

  const tinhShop = tenDaChon('selShopProvince');
  if (!tinhShop) { showToast('⚠️ Vui lòng chọn Tỉnh/Thành phố của gian hàng!'); return; }

  const body = {
    UserId     : currentUser.ma_user,
    StoreName  : document.getElementById('selShopName').value.trim(),
    Phone      : document.getElementById('selPhone').value.trim(),
    Category   : document.getElementById('selCat').value,
    Description: document.getElementById('sellerDesc').value.trim(),
    Address    : tinhShop
  };


  try {
    const res    = await fetch('/api/dang-ky-gian-hang', {
      method : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body   : JSON.stringify(body)
    });
    const result = await res.json();
    showToast(result.status ? '🎉 ' + result.message : '❌ ' + result.message);
    if (result.status) closeModal('sellerModal');
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}
let currentPermType = 'user'; // Mặc định là phân quyền theo user




// Thêm hàm render bảng Sellers trong admin (tab sellers)
async function renderAdminSellers() {
  try {
    const res    = await fetch('/api/seller-requests');
    const result = await res.json();

    if (!result.status) {
      showToast('❌ ' + (result.message || 'Không thể tải danh sách yêu cầu người bán!'));
      return;
    }
    const tbody  = document.getElementById('tblAdminSellersBody');

    if (!result.data || !result.data.length) {
      tbody.innerHTML = `<tr><td colspan="8" style="text-align:center; color:var(--text-muted);">Chưa có yêu cầu nào</td></tr>`;
      return;
    }

    // 013: bộ lọc trạng thái — đọc dropdown, loc client trước khi vẽ bảng
    const locStatus = document.getElementById('sellerReqFilterStatus')?.value || 'all';
    let listLoc = result.data;
    if (locStatus !== 'all') listLoc = listLoc.filter(r => r.status === locStatus);

    if (!listLoc.length) {
      tbody.innerHTML = `<tr><td colspan="8" style="text-align:center; color:var(--text-muted);">Không tìm thấy kết quả</td></tr>`;
      return;
    }

    tbody.innerHTML = listLoc.map(r => `
      <tr>
        <td><b>${escHtml(r.shop_name)}</b></td>
        <td>${escHtml(r.ten_user)}</td>
        <td>${escHtml(r.phone)}</td>
        <td>${escHtml(r.category)}</td>
        <td style="max-width:160px; font-size:12px; color:var(--text-secondary);">${escHtml(r.description || '—')}</td>
        <td>
          ${r.status === 'pending'  ? '<span class="badge-status status-pending">Chờ duyệt</span>'   : ''}
          ${r.status === 'approved' ? '<span class="badge-status status-confirmed">Đã duyệt</span>'  : ''}
          ${r.status === 'rejected' ? '<span class="badge-status status-cancelled">Từ chối</span>'   : ''}
        </td>
        <td style="max-width:160px; font-size:12px; color:var(--text-secondary);">
          ${r.status === 'rejected' ? escHtml(r.reject_reason || '—') : '—'}
        </td>
        <td>
          ${r.status === 'pending' ? `
            <button class="admin-action-btn btn-confirm" onclick="duyetSeller(${r.request_id})">✅ Duyệt</button>
            <button class="admin-action-btn btn-cancel"  onclick="tuChoiSeller(${r.request_id})">❌ Từ chối</button>
          ` : '—'}
        </td>
      </tr>
    `).join('');

    // Cập nhật badge số đơn chờ
    const pending = result.data.filter(r => r.status === 'pending').length;
    document.getElementById('sellerPendingBadge').textContent = pending ? `(${pending})` : '';

  } catch (e) {
    showToast('❌ Không thể tải danh sách yêu cầu người bán!');
  }
}

async function duyetSeller(request_id) {
  if (!confirm('Xác nhận duyệt yêu cầu này? Tài khoản sẽ được cấp quyền Seller.')) return;
  try {
    const res = await fetch(`/api/duyet-seller/${request_id}`, {
      method : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body   : JSON.stringify({}) // ReviewedBy lấy từ session phía server
    });
    const result = await res.json();
    showToast(result.status ? '✅ ' + result.message : '❌ ' + result.message);
    renderAdminSellers(); // Reload bảng
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}

async function tuChoiSeller(request_id) {
  const ly_do = prompt('Lý do từ chối (bắt buộc):') ?? '';
  try {
    const res = await fetch(`/api/tu-choi-seller/${request_id}`, {
      method : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body   : JSON.stringify({ ly_do }) // ReviewedBy lấy từ session phía server
    });
    const result = await res.json();
    showToast(result.status ? '✅ ' + result.message : '❌ ' + result.message);
    renderAdminSellers();
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}
// Load danh mục từ API đổ vào tất cả dropdowns
// Load danh mục từ API đổ vào dropdown + bộ lọc (value = TÊN danh mục,
// vì applyUserFilters so sánh với p.category_name)
async function loadCategories() {
  try {
    const res    = await fetch('/api/categories');
    const result = await res.json();
    if (!result.status || !Array.isArray(result.data)) return;

    // API trả category_name; chấp nhận cả name nếu backend đổi sau này
    const ds = result.data.map(c => ({ name: c.category_name ?? c.name ?? '' }))
                         .filter(c => c.name);

    const options = ds.map(c =>
      `<option value="${escHtml(c.name)}">${escHtml(c.name)}</option>`
    ).join('');

    // Dropdown đăng ký gian hàng
    const selCat = document.getElementById('selCat');
    if (selCat) selCat.innerHTML = options;

    // Dropdown tìm kiếm trên header (giữ lại lựa chọn hiện tại nếu còn)
    const searchCat = document.getElementById('searchCategorySelect');
    if (searchCat) {
      const dangChon = searchCat.value;
      searchCat.innerHTML = `<option value="all">Tất cả danh mục</option>` + options;
      if ([...searchCat.options].some(o => o.value === dangChon)) searchCat.value = dangChon;
    }

    // Checkbox lọc ở sidebar (giữ lại các ô đang tick)
    const filterCatList = document.getElementById('filterCatList');
    if (filterCatList) {
      const daTick = new Set(
        [...filterCatList.querySelectorAll('input:checked')].map(cb => cb.value));
      filterCatList.innerHTML = ds.map(c => `
        <label class="filter-option">
          <input type="checkbox" value="${escHtml(c.name)}"
                 ${daTick.has(c.name) ? 'checked' : ''}
                 onchange="applyUserFilters()"> ${escHtml(c.name)}
        </label>
      `).join('');
    }

    // KHÔNG đụng tới #prodCategory ở đây: modal sản phẩm cần value là ID,
    // do loadCategoriesForProductModal() lo mỗi lần mở modal.
  } catch (e) {
    console.error('Lỗi load categories:', e);
  }
}
function renderUserProducts(arr) {
   if (!arr || arr.length === 0) console.trace('renderUserProducts nhận mảng rỗng:', arr);
  const container = document.getElementById('userProductsGrid');
  if (!container) return;

  currentFilteredProducts = arr || [];

  if (!arr || arr.length === 0) {
    container.innerHTML = `
      <div class="empty-state" style="grid-column:1/-1;">
        <div class="icon">📦</div>
        <p>Không tìm thấy sản phẩm</p>
      </div>`;
    document.getElementById('paginationWrap').innerHTML = '';
    return;
  }

  // Đảm bảo currentPage hợp lệ
  const totalPages = Math.ceil(arr.length / ITEMS_PER_PAGE);
  if (currentPage > totalPages) currentPage = totalPages;
  if (currentPage < 1) currentPage = 1;

  // Cắt mảng theo trang hiện tại
  const startIdx = (currentPage - 1) * ITEMS_PER_PAGE;
  const pageItems = arr.slice(startIdx, startIdx + ITEMS_PER_PAGE);

  container.innerHTML = pageItems.map(p => `
    <div class="product-card" onclick="openProductDetail(${p.id})">
      <div class="card-img">
        ${
          p.image_url
            ? `<img src="/static/${escHtml(p.image_url)}"
                    alt="${escHtml(p.name)}"
                    style="width:100%;height:100%;object-fit:cover;">`
            : escHtml(p.emoji || '📦')
        }
      </div>
      <div class="card-body">
        <div class="card-title">${escHtml(p.name)}</div>
        <div style="font-size:12px; color:var(--text-muted); margin:2px 0 6px;
                    white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
                    display:flex; align-items:center; gap:4px;">
          🏪 ${escHtml(p.shop || 'Pobby Official')}
        </div>
        ${p.old_price ? `<div style="font-size:12px; color:var(--text-muted); text-decoration:line-through;">${Number(p.old_price).toLocaleString('vi-VN')}đ</div>` : ''}
        <div class="card-price">${Number(p.price).toLocaleString('vi-VN')}đ</div>
        <div class="card-footer">
          <span style="font-size:11px; color:var(--text-muted);">Đã bán ${p.sold || 0}</span>
          <button class="add-cart-btn" onclick="event.stopPropagation(); addToCart(${p.id}, 1, ${p.price})">+ Giỏ hàng</button>
        </div>
      </div>
    </div>`).join('');

  renderPagination(arr.length);
}
function renderPagination(totalItems) {
  const wrap = document.getElementById('paginationWrap');
  const totalPages = Math.ceil(totalItems / ITEMS_PER_PAGE);

  if (totalPages <= 1) {
    wrap.innerHTML = '';
    return;
  }

  let html = '';

  // Nút "Trước"
  html += `<button onclick="goToPage(${currentPage - 1})"
    ${currentPage === 1 ? 'disabled' : ''}
    style="padding:6px 12px; border:1px solid var(--border); border-radius:6px;
           background:white; cursor:${currentPage === 1 ? 'default' : 'pointer'};
           opacity:${currentPage === 1 ? '0.4' : '1'}; font-family:inherit;">‹</button>`;

  // Các nút số trang
  for (let i = 1; i <= totalPages; i++) {
    const active = i === currentPage;
    html += `<button onclick="goToPage(${i})"
      style="padding:6px 12px; border:1px solid var(--border); border-radius:6px;
             background:${active ? 'var(--primary)' : 'white'};
             color:${active ? 'white' : 'var(--text)'};
             font-weight:${active ? '700' : '400'};
             cursor:pointer; font-family:inherit;">${i}</button>`;
  }

  // Nút "Sau"
  html += `<button onclick="goToPage(${currentPage + 1})"
    ${currentPage === totalPages ? 'disabled' : ''}
    style="padding:6px 12px; border:1px solid var(--border); border-radius:6px;
           background:white; cursor:${currentPage === totalPages ? 'default' : 'pointer'};
           opacity:${currentPage === totalPages ? '0.4' : '1'}; font-family:inherit;">›</button>`;

  wrap.innerHTML = html;
}

function goToPage(page) {
  const totalPages = Math.ceil(currentFilteredProducts.length / ITEMS_PER_PAGE);
  if (page < 1 || page > totalPages) return;
  currentPage = page;
  renderUserProducts(currentFilteredProducts);

  // Cuộn lên đầu khu vực sản phẩm cho dễ nhìn
  document.getElementById('userProductsGrid').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// Hàm mở modal đăng ký gian hàng - load categories trước
function openSellerRegisterModal() {
  if (!currentUser) {
    showToast('⚠️ Vui lòng đăng nhập trước khi đăng ký bán hàng!');
    openAuthModal();

    return;
  }

  // Kiểm tra nhanh thông tin tài khoản ngay từ client
  const thieu = [];
  if (!currentUser.ten_user)  thieu.push('Họ tên');
  if (!currentUser.sdt || currentUser.sdt === 'Chưa có SĐT')        thieu.push('Số điện thoại');
  if (!currentUser.dia_chi || currentUser.dia_chi === 'Chưa có địa chỉ')      thieu.push('Địa chỉ');
  if (!currentUser.cmnd || currentUser.cmnd === 'Chưa cập nhật CMND')        thieu.push('CMND/CCCD');

  if (thieu.length > 0) {
    showToast(`⚠️ Vui lòng cập nhật: ${thieu.join(', ')} trước khi đăng ký bán hàng!`);
    openProfileModal(); // Đưa thẳng vào trang cập nhật thông tin
    return;
  }
  napTinh('selShopProvince');

  loadCategories();
  document.getElementById('sellerModal').classList.add('show');
}
// ==========================================
// QUẢN LÝ SẢN PHẨM (ADMIN) - THÊM VÀO main.js
// ==========================================

// ─── RENDER BẢNG SẢN PHẨM ADMIN ─────────────────────────────────────────────
async function renderAdminProducts() {
  const tbody = document.getElementById('tblAdminProductsBody');
  tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:20px; color:var(--text-muted);">Đang tải...</td></tr>`;

  const canAdd    = hasPermission('products', 'them');
  const canEdit   = hasPermission('products', 'sua');
  const showActionCol = canEdit; // 015: bỏ nút Xóa (không tồn tại route DELETE /api/products)

  // Ẩn/hiện nút Thêm
  const btnAdd = document.querySelector('#pane-products .checkout-btn');
  if (btnAdd) btnAdd.style.display = canAdd ? '' : 'none';

  try {
    const res    = await fetch('/api/products');
    const result = await res.json();

    if (!result.status || !result.data.length) {
      tbody.innerHTML = `<tr><td colspan="${showActionCol ? 7 : 6}" style="text-align:center; color:var(--text-muted);">Chưa có sản phẩm nào</td></tr>`;
      return;
    }

    // Ẩn/hiện header cột Thao tác
    const thaoTacHeader = document.querySelector('#pane-products thead tr th:last-child');
    if (thaoTacHeader) thaoTacHeader.style.display = showActionCol ? '' : 'none';

    tbody.innerHTML = result.data.map(p => `
      <tr>
        <td style="text-align:center;">
          ${
            p.image_url
              ? `<img src="/static/${escHtml(p.image_url)}"
                    alt="${escHtml(p.name)}"
                    style="
                        width:50px;
                        height:50px;
                        object-fit:cover;
                        border-radius:8px;
                        border:1px solid #ddd;
                    ">`
              : `<span style="font-size:28px">${escHtml(p.emoji || '📦')}</span>`
          }
        </td>
        <td>
          <div style="font-weight:600;">${escHtml(p.name)}</div>
          <div style="font-size:11px; color:var(--text-muted);">${escHtml(p.description || '')}</div>
        </td>
        <td>
          <span class="badge-status status-confirmed" style="font-size:11px;">
            ${escHtml(p.category_name || '—')}
          </span>
        </td>
        <td>
          <div style="font-weight:700; color:var(--red);">
            ${Number(p.price).toLocaleString('vi-VN')}đ
          </div>
          ${p.old_price
            ? `<div style="font-size:11px; color:var(--text-muted); text-decoration:line-through;">
                 ${Number(p.old_price).toLocaleString('vi-VN')}đ
               </div>`
            : ''}
        </td>
        <td style="text-align:center;">
          <span style="font-weight:600; color:${p.quantity <= 5 ? 'var(--red)' : 'var(--text)'};">
            ${p.quantity || 0}
          </span>
        </td>
        <td style="text-align:center;">${p.sold || 0}</td>

        ${showActionCol ? `
        <td>
          ${canEdit
            ? `<button class="admin-action-btn btn-edit"
                        onclick="openEditProductModal(${p.id})">✏️ Sửa</button>`
            : ''}
        </td>` : ''}
      </tr>
    `).join('');

  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="${showActionCol ? 7 : 6}" style="text-align:center; color:var(--red);">❌ Lỗi tải dữ liệu</td></tr>`;
    console.error('Lỗi renderAdminProducts:', e);
  }
}

// ─── MỞ MODAL THÊM SẢN PHẨM MỚI ─────────────────────────────────────────────
async function openAddProductModal() {
  // Reset form
  document.getElementById('adminProductModalTitle').textContent = '➕ Thêm sản phẩm mới';
  document.getElementById('editProductId').value = '';
  document.getElementById('prodName').value      = '';
  document.getElementById('prodPrice').value     = '';
  document.getElementById('prodOldPrice').value  = '';
  document.getElementById('prodStock').value     = '';
  document.getElementById('prodEmoji').value     = '';
  document.getElementById('prodShop').value      = '';
  document.getElementById('prodDesc').value      = '';
  delete document.getElementById('editProductId').dataset.sellerMode;
  khoaGiaTonKhoSellerMode(false);

  // Load categories vào dropdown
  await loadCategoriesForProductModal();

  document.getElementById('adminProductModal').classList.add('show');
}

// ─── MỞ MODAL SỬA SẢN PHẨM ───────────────────────────────────────────────────
async function openEditProductModal(productId) {
  try {
    const res    = await fetch(`/api/products/${productId}`);
    const result = await res.json();

    if (!result.status) { showToast('❌ Không tìm thấy sản phẩm!'); return; }

    const p = result.data;

    document.getElementById('adminProductModalTitle').textContent = '✏️ Chỉnh sửa sản phẩm';
    document.getElementById('editProductId').value = p.id;
    document.getElementById('prodName').value      = p.name;
    document.getElementById('prodPrice').value     = p.price;
    document.getElementById('prodOldPrice').value  = p.old_price || '';
    document.getElementById('prodStock').value     = p.quantity;
    document.getElementById('prodEmoji').value     = p.emoji || '';
    document.getElementById('prodShop').value      = p.shop || '';
    document.getElementById('prodDesc').value      = p.description || '';
    delete document.getElementById('editProductId').dataset.sellerMode;
    khoaGiaTonKhoSellerMode(false);

    // Load categories và chọn đúng danh mục hiện tại
    await loadCategoriesForProductModal(p.category_name);

    document.getElementById('adminProductModal').classList.add('show');

  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}




// ─── LƯU SẢN PHẨM (THÊM MỚI HOẶC CẬP NHẬT) ─────────────────────────────────
async function handleSaveProduct(e) {
    e.preventDefault();

    const productId    = document.getElementById('editProductId').value;
    const isEdit       = !!productId;
    const isSellerMode = document.getElementById('editProductId').dataset.sellerMode === 'true';

    // ── 1. Lấy store_id ──────────────────────────────────────
    const storeId = isSellerMode
        ? currentUser?.store?.store_id
        : (document.getElementById('prodStoreId')?.value || 1);

    // ── 2. Validate cơ bản ───────────────────────────────────
    const name       = document.getElementById('prodName').value.trim();
    const price      = document.getElementById('prodPrice').value;
    const categoryId = document.getElementById('prodCategory').value;
    const emoji      = document.getElementById('prodEmoji').value.trim();

    if (!name)       { showToast('⚠️ Tên sản phẩm không được trống!');  return; }
    if (!price)      { showToast('⚠️ Giá sản phẩm không được trống!');  return; }
    if (!categoryId) { showToast('⚠️ Vui lòng chọn danh mục!');         return; }
    if (!emoji)      { showToast('⚠️ Vui lòng nhập emoji đại diện!');    return; }
    if (!storeId)    { showToast('⚠️ Không xác định được gian hàng!');   return; }

    // ── 3. CHECK QUYỀN SELLER — PHẢI Ở ĐÂY, TRƯỚC KHI GỌI API ──
    if (isSellerMode && isEdit) {
        try {
            const checkRes    = await fetch(`/api/products/${productId}`);
            const checkResult = await checkRes.json();

            if (!checkResult.status) {
                showToast('❌ Không tìm thấy sản phẩm!');
                return;
            }

            // So sánh store_id của sản phẩm với store của Seller đang đăng nhập
            if (checkResult.data.store_id !== currentUser?.store?.store_id) {
                showToast('❌ Bạn không có quyền sửa sản phẩm này!');
                return;
            }
        } catch (err) {
            showToast('❌ Lỗi kiểm tra quyền!');
            return;
        }
    }

    // ── 4. Build payload ─────────────────────────────────────
    const payload = {
        name        : name,
        price       : price,
        old_price   : document.getElementById('prodOldPrice').value || null,
        quantity    : document.getElementById('prodStock').value,
        emoji       : emoji,
        shop        : document.getElementById('prodShop').value.trim(),
        description : document.getElementById('prodDesc').value.trim(),
        category_id : categoryId,
        store_id    : storeId
    };

    // ── 5. Gọi API ───────────────────────────────────────────
    const url    = isEdit
        ? `/api/products/${productId}`
        : `/api/products`;
    const method = isEdit ? 'PUT' : 'POST';

    try {
        const res    = await fetch(url, {
            method,
            headers: { 'Content-Type': 'application/json' },
            body   : JSON.stringify(payload)
        });
        const result = await res.json();

        if (result.status) {
    showToast(isEdit ? '✅ Cập nhật thành công!' : '✅ Thêm sản phẩm thành công!');
    closeModal('adminProductModal');

    if (isSellerMode) {
        renderSellerProducts();
    } else {
        renderAdminProducts();
    }

    loadProducts();

    // ✅ Chỉ cần cập nhật dashboard khi thêm mới (không phải sửa)
    if (!isEdit) initAdminDashboard();
} else {
            showToast('❌ ' + result.message);
        }

    } catch (err) {
        showToast('❌ Lỗi kết nối!');
    }
}

// ─── RENDER DANH MỤC ADMIN ───────────────────────────────────────────────────
function hienThiMessageDanhMuc(message, ok) {
  const el = document.getElementById('catMessage');
  if (!el) return;
  el.style.display = 'block';
  el.textContent = message;
  el.style.color = ok ? 'var(--green)' : 'var(--red)';
}
// ─── DANH MỤC (QUẢN LÝ) ───
let allAdminCategories = [];

function escHtml(s) {
  return String(s ?? '').replace(/[&<>"']/g, ch =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
}

// Gọi API rồi vẽ bảng (switchAdminTab gọi hàm này)
async function renderAdminCategories() {
  const tbody = document.getElementById('tblAdminCategoriesBody');
  if (!tbody) return;
  tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; padding:20px;
                     color:var(--text-muted);">Đang tải...</td></tr>`;
  try {
    const res    = await fetch('/api/categories');
    const result = await res.json();
    if (!result.status) {
      tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; color:var(--red);">
                         ❌ ${escHtml(result.message || 'Không tải được danh mục!')}</td></tr>`;
      return;
    }
    allAdminCategories = result.data || [];
    veBangDanhMuc();
  } catch (e) {
    console.error('Lỗi renderAdminCategories:', e);
    tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; color:var(--red);">❌ Lỗi tải dữ liệu</td></tr>`;
  }
}
function veBangDanhMuc() {
  const tbody = document.getElementById('tblAdminCategoriesBody');
  if (!tbody) return;
  const tuKhoa = (document.getElementById('catSearchFilter')?.value || '').trim().toLowerCase();
  const ds = allAdminCategories.filter(c =>
    !tuKhoa || (c.category_name || '').toLowerCase().includes(tuKhoa));

  if (!ds.length) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; color:var(--text-muted);">
      ${allAdminCategories.length ? 'Không tìm thấy kết quả' : 'Chưa có danh mục nào'}</td></tr>`;
    return;
  }

  tbody.innerHTML = ds.map(c => `
    <tr>
      <td style="font-weight:700; color:var(--text-muted);">#${c.category_id}</td>
      <td style="font-weight:600;">${escHtml(c.category_name)}</td>
      <td>
        <span style="background:var(--primary-light); color:var(--primary);
                     padding:3px 10px; border-radius:20px; font-weight:700; font-size:13px;">
          ${Number(c.platform_fee_percent || 0)}%
        </span>
      </td>
      <td style="color:var(--text-muted);">${c.so_san_pham || 0} sản phẩm</td>
      <td>
        <button class="admin-action-btn btn-edit" onclick="openEditCategoryModal(${c.category_id})">✏️ Sửa</button>
        <button class="admin-action-btn btn-delete" onclick="deleteCategory(${c.category_id})">🗑️ Xóa</button>
      </td>
    </tr>
  `).join('');
}


// Modal thêm/sửa danh mục
function openAddCategoryModal() {
  document.getElementById('catModalTitle').textContent  = '+ Thêm danh mục';
  document.getElementById('catModalCatId').value  = '';
  document.getElementById('catModalName').value   = '';
  document.getElementById('catModalFee').value    = '0';
  document.getElementById('categoryModal').classList.add('show');
}

function openEditCategoryModal(id) {
  const c = allAdminCategories.find(x => x.category_id === id);
  if (!c) { showToast('❌ Không tìm thấy danh mục!'); return; }
  document.getElementById('catModalTitle').textContent = '✏️ Sửa danh mục';
  document.getElementById('catModalCatId').value = c.category_id;
  document.getElementById('catModalName').value  = c.category_name;
  document.getElementById('catModalFee').value   = c.platform_fee_percent || 0;
  document.getElementById('categoryModal').classList.add('show');
}

async function handleSaveCategory() {
  const id   = document.getElementById('catModalCatId').value;
  const name = document.getElementById('catModalName').value.trim();
  const fee  = parseFloat(document.getElementById('catModalFee').value) || 0;

  if (!name) { showToast('⚠️ Tên danh mục không được để trống!'); return; }
  if (fee < 0 || fee > 50) { showToast('⚠️ Phí sàn phải từ 0% đến 50%!'); return; }

  try {
    // URL tương đối: cookie session mới được gửi kèm
    const res = await fetch(id ? `/api/categories/${id}` : '/api/categories', {
      method : id ? 'PUT' : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body   : JSON.stringify({ name, phi_san: fee })
    });
    const result = await res.json();
    showToast((result.status ? '✅ ' : '❌ ') + result.message);
    hienThiMessageDanhMuc(result.message, result.status);
    if (result.status) {
      closeModal('categoryModal');
      renderAdminCategories();
      loadCategories();   // cập nhật luôn dropdown/bộ lọc ngoài trang mua sắm
    }
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}
async function deleteCategory(id) {
  const c = allAdminCategories.find(x => x.category_id === id);
  if (!confirm(`Xóa danh mục "${c ? c.category_name : '#' + id}"?`)) return;
  try {
    const res    = await fetch(`/api/categories/${id}`, { method: 'DELETE' });
    const result = await res.json();
    showToast((result.status ? '✅ ' : '❌ ') + result.message);
    hienThiMessageDanhMuc(result.message, result.status);
    if (result.status) { renderAdminCategories(); loadCategories(); }
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}
// Biến lưu phí sàn của danh mục đang chọn
// Phí sàn (%) của danh mục đang chọn trong modal sản phẩm
let currentCategoryFee = 0;

// Nạp danh mục vào <select id="prodCategory"> và gắn phí sàn vào data-fee
async function loadCategoriesForProductModal(selectedName = null) {
  try {
    // Dùng URL tương đối (giống các API khác) — tránh lỗi CORS khi
    // trang mở bằng 127.0.0.1 nhưng gọi localhost:5000
    const res    = await fetch('/api/categories');
    const result = await res.json();
    if (!result.status) return;
    const mk = document.getElementById('prodDiscount');
  if (mk) mk.value = '';

    const select = document.getElementById('prodCategory');
    if (!select) return;

    select.innerHTML = result.data.map(c => {
      // Chấp nhận cả 2 kiểu tên field mà backend có thể trả về
      const id   = c.id   ?? c.category_id;
      const name = c.name ?? c.category_name;
      const fee  = c.platform_fee_percent ?? c.phi_san ?? 0;
      const sel  = (selectedName !== null && selectedName === name) ? 'selected' : '';
      return `<option value="${id}" data-fee="${fee}" ${sel}>${escHtml(name)}</option>`;
    }).join('');

    // Tính phí ngay sau khi có danh mục (kể cả khi mở modal SỬA:
    // giá được gán bằng .value nên sự kiện 'input' không tự bắn)
    onCategoryChange();
  } catch (e) {
    console.error('Lỗi load categories cho modal:', e);
  }
}
// Khi đổi danh mục → cập nhật phí và tính lại
// Khi đổi danh mục → cập nhật phí; nếu đang tăng giá theo % thì tính lại giá bán
function onCategoryChange() {
  const select = document.getElementById('prodCategory');
  const option = select ? select.options[select.selectedIndex] : null;
  currentCategoryFee = parseFloat(option?.dataset.fee || 0) || 0;
  applyDiscount();
}

function tinhPhiSan() {
  const fmt    = n => Math.round(n).toLocaleString('vi-VN') + 'đ';
  const giaGoc = parseFloat(document.getElementById('prodOldPrice')?.value) || 0;
  const giaBan = parseFloat(document.getElementById('prodPrice')?.value) || 0;
  const tiLe   = currentCategoryFee / 100;

  // ── Khối 1: thực nhận nếu bán đúng giá gốc ──
  const boxGoc = document.getElementById('feeGocBox');
  if (boxGoc) {
    if (giaGoc > 0) {
      const phiGoc = Math.round(giaGoc * tiLe);
      document.getElementById('feeGocLabel').textContent  = `Phí sàn (${currentCategoryFee}%):`;
      document.getElementById('feeGocValue').textContent  = fmt(giaGoc);
      document.getElementById('feeGocPhi').textContent    = '- ' + fmt(phiGoc);
      document.getElementById('feeGocSauPhi').textContent = fmt(giaGoc - phiGoc);
      boxGoc.style.display = 'block';
    } else {
      boxGoc.style.display = 'none';
    }
  }

  // ── Khối 2: giá bán → thực nhận ──
  const box = document.getElementById('feeBreakdownBox');
  if (!box) return;
  if (giaBan <= 0) { box.style.display = 'none'; return; }

  const phiSan   = Math.round(giaBan * tiLe);
  const thucNhan = giaBan - phiSan;
  document.getElementById('feeBreakLabel').textContent    = `Phí sàn (${currentCategoryFee}%):`;
  document.getElementById('feeBreakGiaBan').textContent   = fmt(giaBan);
  document.getElementById('feeBreakPhiSan').textContent   = '- ' + fmt(phiSan);
  document.getElementById('feeBreakThucNhan').textContent = fmt(thucNhan);

  // Khách có thấy giảm giá không?
  const rowGiam = document.getElementById('feeBreakGiamRow');
  const elGiam  = document.getElementById('feeBreakGiam');
  if (giaGoc > 0) {
    if (giaBan < giaGoc) {
      const pct = (1 - giaBan / giaGoc) * 100;
      elGiam.textContent = `Giảm ${pct.toFixed(pct % 1 ? 1 : 0)}% (giá gốc bị gạch)`;
      elGiam.style.color = 'var(--green)';
    } else {
      elGiam.textContent = 'Giá bán ≥ giá gốc → không hiện giảm giá';
      elGiam.style.color = 'var(--red)';
    }
    rowGiam.style.display = 'flex';
  } else {
    rowGiam.style.display = 'none';
  }

  box.style.display = 'block';
}

// Giảm % → tự điền Giá bán
function applyDiscount() {
  const giaGoc = parseFloat(document.getElementById('prodOldPrice')?.value) || 0;
  const raw    = document.getElementById('prodDiscount')?.value ?? '';
  const pct    = parseFloat(raw);

  if (raw !== '' && !isNaN(pct) && pct >= 0 && pct < 100 && giaGoc > 0) {
    document.getElementById('prodPrice').value = Math.round(giaGoc * (1 - pct / 100));
  }
  tinhPhiSan();
}

function setDiscount(pct) {
  const giaGoc = parseFloat(document.getElementById('prodOldPrice').value) || 0;
  if (giaGoc <= 0) { showToast('⚠️ Nhập giá gốc trước để giảm giá theo %!'); return; }
  document.getElementById('prodDiscount').value = pct;
  applyDiscount();
}

// Tự sửa giá bán bằng tay → bỏ chế độ %
function onGiaBanInput() {
  const d = document.getElementById('prodDiscount');
  if (d) d.value = '';
  tinhPhiSan();
}
function openAddSellerProductModal() {
    // Reset form (dùng lại adminProductModal hoặc tạo modal riêng)
    khoaGiaTonKhoSellerMode(false);
    document.getElementById('prodShop').value = '';
    document.getElementById('adminProductModalTitle').textContent = '➕ Thêm sản phẩm vào gian hàng';
    document.getElementById('editProductId').value = '';
    document.getElementById('prodName').value      = '';
    document.getElementById('prodPrice').value     = '';
    document.getElementById('prodOldPrice').value  = '';
    document.getElementById('prodStock').value     = '';
    document.getElementById('prodEmoji').value     = '';
    document.getElementById('prodDesc').value      = '';

    // Ghi nhớ đây là form của Seller để handleSaveProduct biết dùng store_id nào
    document.getElementById('editProductId').dataset.sellerMode = 'true';

    loadCategoriesForProductModal();
    document.getElementById('adminProductModal').classList.add('show');
}
function toggleEmojiPicker() {
  const picker = document.getElementById('emojiPicker');
  picker.style.display = picker.style.display === 'none' ? 'block' : 'none';

  // Lần đầu mở → render các emoji thành thẻ span có thể click
  if (picker.style.display === 'block' && !picker.dataset.rendered) {
    picker.querySelectorAll('.emoji-grid').forEach(grid => {
      const emojis = grid.textContent.trim().split(/\s+/);
      grid.innerHTML = emojis.map(em =>
        `<span onclick="selectEmoji('${em}')" title="${em}">${em}</span>`
      ).join('');
    });
    picker.dataset.rendered = 'true';
  }
}

function selectEmoji(emoji) {
  document.getElementById('prodEmoji').value = emoji;
  document.getElementById('emojiPicker').style.display = 'none';
}

// Đóng picker khi click ra ngoài
document.addEventListener('click', function(e) {
  const picker = document.getElementById('emojiPicker');
  if (picker && !picker.contains(e.target) && !e.target.closest('[onclick="toggleEmojiPicker()"]')) {
    picker.style.display = 'none';
  }
});
// ─── RENDER BẢNG QUẢN LÝ TÀI KHOẢN ──────────────────────────────────────────
async function renderAdminUsers() {
  const tbody = document.getElementById('tblAdminUsersBody');
  tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:20px;
                     color:var(--text-muted);">Đang tải...</td></tr>`;

  try {
    const res    = await fetch('/api/users');
    const result = await res.json();

    if (!result.status) {
      // 009 US3: Quản lý không có quyền xem danh sách đầy đủ (khoá/cấp lại vẫn qua endpoint riêng)
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;
                         color:var(--red);">🚫 ${escHtml(result.message || 'Bạn không có quyền xem danh sách tài khoản!')}</td></tr>`;
      return;
    }

    if (!result.data.length) {
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;
                         color:var(--text-muted);">Không có tài khoản nào</td></tr>`;
      return;
    }

    // 015 FR-005/012: Admin và Quản lý cùng xem danh sách; hành động theo vai trò
    const maQuyen  = currentUser ? (currentUser.ma_nhom_quyen || currentUser.Role_id) : 4;
    const laQuanLy = maQuyen === 2 || currentUser?.role === 'Quản lý';
    const laAdmin  = maQuyen === 1 || currentUser?.role === 'Admin';

    const roleFilter   = document.getElementById('userRoleFilter').value;
    const searchFilter = document.getElementById('userSearchFilter').value.trim().toLowerCase();
    let data = result.data;

    if (searchFilter) {
      data = data.filter(u =>
        (u.ten_user    || '').toLowerCase().includes(searchFilter) ||
        (u.tendangnhap || '').toLowerCase().includes(searchFilter) ||
        (u.sdt         || '').includes(searchFilter)
      );
    }

    if (roleFilter !== 'all') {
      const targetRole = VAI_TRO_CHUAN.find(r =>
        r.RoleName.toLowerCase() === roleFilter.toLowerCase()
      );
      if (targetRole) data = data.filter(u => u.ma_nhom_quyen === targetRole.RoleId);
    }

    if (!data.length) {
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;
                         color:var(--text-muted);">Không tìm thấy kết quả</td></tr>`;
      return;
    }

    tbody.innerHTML = data.map(u => {
      const roleName = getRoleName(u.ma_nhom_quyen);
      const roleCls  = getRoleCls(u.ma_nhom_quyen);
      const isMe     = u.ma_user === currentUser?.ma_user;

      // ✅ Đọc trang_thai từ backend — dùng class design system sẵn có
      const isBanned   = u.trang_thai === 'banned';
      const statusHtml = isBanned
        ? `<span class="user-status-banned">🔒 Đã khóa</span>`
        : `<span class="user-status-active">✅ Hoạt động</span>`;

            // 017: Quản lý chỉ khóa/mở + cấp lại mật khẩu cho Seller/Khách hàng
      let hanhDong = '';
      if (isMe) {
        hanhDong = '<span style="font-size:12px; color:var(--text-muted);">Tài khoản của bạn</span>';
      } else if (laAdmin && u.ma_nhom_quyen === 2) {
        // escHtml: JSON.stringify sinh dấu " nên phải đổi thành &quot; trước khi đặt vào onclick="..."
        const n       = escHtml(JSON.stringify(String(u.ten_user || '')));
        const status  = escHtml(JSON.stringify(isBanned ? 'active' : 'banned'));
        const current = escHtml(JSON.stringify(u.trang_thai || 'active'));
        hanhDong = '<button class="admin-action-btn btn-edit" onclick="openEditUserModal(' + u.ma_user + ', ' + n + ', 2, ' + current + ')">✏️ Sửa</button>' +
          '<button class="admin-action-btn btn-cancel" onclick="xacNhanKhoaQuanLy(' + u.ma_user + ', ' + status + ', ' + n + ')">' + (isBanned ? '🔓 Mở khóa' : '🔒 Khóa') + '</button>' +
          '<button class="admin-action-btn btn-confirm" onclick="xacNhanResetQuanLy(' + u.ma_user + ', ' + n + ')">🔑 Reset</button>' +
          '<button class="admin-action-btn btn-cancel" onclick="xacNhanXoaQuanLy(' + u.ma_user + ', ' + n + ')">🗑️ Xóa</button>';
      } else if (laAdmin && (u.ma_nhom_quyen === 3 || u.ma_nhom_quyen === 4)) {
        const n = escHtml(JSON.stringify(String(u.ten_user || '')));
        const status = escHtml(JSON.stringify(isBanned ? 'active' : 'banned'));
        hanhDong = '<button class="admin-action-btn ' + (isBanned ? 'btn-edit' : 'btn-cancel') + '" onclick="xacNhanKhoaAdminTaiKhoan(' + u.ma_user + ', ' + status + ', ' + n + ')">' +
          (isBanned ? '🔓 Mở khóa' : '🔒 Khóa') + '</button>' +
          '<button class="admin-action-btn btn-confirm" onclick="moModalCapLaiMatKhau(' + u.ma_user + ', ' + n + ')">🔑 Cấp lại mật khẩu</button>';
      } else if (laQuanLy && (u.ma_nhom_quyen === 3 || u.ma_nhom_quyen === 4)) {
        const tenAnToan = escHtml(JSON.stringify(String(u.ten_user || '')));
        hanhDong = `
          <button class="admin-action-btn ${isBanned ? 'btn-edit' : 'btn-cancel'}"
                  onclick="capNhatTrangThaiNhanh(${u.ma_user}, '${isBanned ? 'active' : 'banned'}')">
            ${isBanned ? '🔓 Mở khóa' : '🔒 Khóa'}
          </button>
          <button class="admin-action-btn btn-confirm"
                  onclick="moModalCapLaiMatKhau(${u.ma_user}, ${tenAnToan})">
            🔑 Cấp lại mật khẩu
          </button>`;
      } else {
        hanhDong = '<span style="font-size:12px; color:var(--text-muted);">Chỉ xem</span>';
      }
      return `
        <tr style="${isBanned ? 'opacity:0.6;' : ''}">
          <td style="font-weight:700; color:var(--text-muted);">#${u.ma_user}</td>
          <td>
            <div style="font-weight:600;">${escHtml(u.ten_user)}</div>
            <div style="font-size:11px; color:var(--text-muted);">@${escHtml(u.tendangnhap)}</div>
          </td>
          <td style="font-size:13px; color:var(--text-secondary);">${escHtml(u.tendangnhap)}</td>
          <td style="font-size:13px;">${escHtml(u.sdt || '—')}</td>
          <td><span class="role-badge ${roleCls}">${escHtml(roleName)}</span></td>
          <td>${statusHtml}</td>
          <td>${hanhDong}</td>
        </tr>
      `;
    }).join('');

  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;
                       color:var(--red);">❌ Lỗi tải dữ liệu</td></tr>`;
  }
}

// ─── MỞ MODAL CHỈNH SỬA USER ─────────────────────────────────────────────────
async function loadCartFromServer() {
  if (!currentUser) return;
  try {
    const userId = currentUser.ma_user || currentUser.UserId;
    const res    = await fetch(`/api/gio-hang/${userId}`);
    const result = await res.json();

    if (result.status === true && Array.isArray(result.data)) {
      // Map về đúng cấu trúc mà handlePlaceOrder cần
      cart = result.data.map(item => ({
        ProductId  : item.ProductId   || item.product_id,
        ProductName: item.ProductName || item.product_name || item.name || `Sản phẩm #${item.ProductId || item.product_id}`,
        Emoji      : item.Emoji       || item.emoji        || '📦',
        ImageUrl  : item.ImageUrl || item.image_url || '',
        StoreId   : item.StoreId   || item.store_id,
        StoreName : item.StoreName || item.store_name || item.shop || '',
        Quantity   : item.Quantity    || item.quantity     || 1,
        UnitPrice  : item.UnitPrice   || item.unit_price   || item.price || 0,
        TotalPrice : (item.Quantity   || item.quantity || 1) *
                     (item.UnitPrice  || item.unit_price || item.price || 0)
      }));
      updateCartBadge();
      dongBoLuaChonGioHang();
      console.log(`✅ Đã load ${cart.length} sản phẩm trong giỏ hàng`);
    } else {
      cart = [];
      selectedCartIds.clear();
      daBoChonIds.clear();
      updateCartBadge();
    }
  } catch (e) {
    console.error('Lỗi load giỏ hàng:', e);
    cart = [];
    selectedCartIds.clear();
    daBoChonIds.clear();
  }
}
async function addToCart(productId, quantity, unitPrice) {
    if (!currentUser) {
        showToast("⚠️ Vui lòng đăng nhập để mua hàng!");
        openAuthModal();
        return;
    }
    await xuLyThemVaoGio(productId, quantity, unitPrice, false);
}

async function xuLyThemVaoGio(productId, quantity, unitPrice, force) {
    try {
        const res = await fetch('/api/gio-hang/them', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                UserId   : currentUser.ma_user || currentUser.UserId,
                ProductId: productId,
                Quantity : quantity,
                UnitPrice: unitPrice
            })
        });
        const result = await res.json();

        if (result.status === true) {
            showToast("🛒 " + result.message);
            loadCartFromServer();
            return;
        }

        showToast("❌ " + result.message);

    } catch (e) {
        showToast("❌ Lỗi kết nối Server!");
    }
}
async function handlePlaceOrder(e) {
  e.preventDefault();

 const street       = document.getElementById('chkAddress').value.trim();
const provinceName = getSelectedProvinceName();
const wardName     = getSelectedWardName();
const receiverName  = document.getElementById('chkName').value.trim();
const receiverPhone = document.getElementById('chkPhone').value.trim();
const paymentMethod = document.getElementById('chkPayment').value;

if (!receiverName || !receiverPhone || !street) {
  showToast('⚠️ Vui lòng điền đầy đủ thông tin giao hàng!');
  return;
}
if (!provinceName || !wardName) {
  showToast('⚠️ Vui lòng chọn Tỉnh/Thành phố và Phường/Xã!');
  return;
}
const receiverAddress = `${street}, ${wardName}, ${provinceName}`;
  // Phase 2: chặn phương thức chưa được backend hỗ trợ.
  if (!CAC_PHUONG_THUC_HO_TRO.includes(paymentMethod)) {
    showToast('⚠️ Phương thức thanh toán này hiện chưa được hỗ trợ!');
    return;
  }
  // Phase 2: chỉ checkout các món được tick; chặn khi chưa chọn gì.
  const matHangChon = getSelectedCartItems();
  if (matHangChon.length === 0) {
    showToast('⚠️ Vui lòng chọn ít nhất một sản phẩm để thanh toán!');
    return;
  }

  const subtotal    = matHangChon.reduce((sum, item) => sum + (item.Quantity * item.UnitPrice), 0);
  const totalAmount = Math.max(0, subtotal + currentShippingFee);

  // Debug: kiểm tra cấu trúc cart trước khi gửi
  console.log("Cart hiện tại:", JSON.stringify(cart, null, 2));

  const orderPayload = {
    UserId         : currentUser.ma_user || currentUser.UserId,
    ReceiverName   : receiverName,
    ReceiverPhone  : receiverPhone,
    ShippingAddress: receiverAddress,
    PaymentMethod  : paymentMethod,
    ShippingFee    : currentShippingFee,
    voucherCode    : (document.getElementById('checkoutVoucherCode')?.value || '').trim(),
    Items: matHangChon.map(item => ({
      // Thử tất cả các tên field có thể có
      ProductId  : item.ProductId   || item.product_id  || item.id,
      ProductName: item.ProductName || item.product_name|| item.name || 'Sản phẩm',
      Emoji      : item.Emoji       || item.emoji        || '📦',
      Quantity   : item.Quantity    || item.quantity     || 1,
      UnitPrice  : item.UnitPrice   || item.unit_price   || item.price || 0,
      TotalPrice : (item.Quantity   || item.quantity     || 1) *
                   (item.UnitPrice  || item.unit_price   || item.price || 0)
    }))
  };

  console.log("Payload gửi lên:", JSON.stringify(orderPayload, null, 2));

  try {
    const response = await fetch('/api/don-hang/dat-hang', {
      method : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body   : JSON.stringify(orderPayload)
    });
    const result = await response.json();

    if (result.status === true) {
      showToast('🎉 ' + result.message);
      closeModal('checkoutModal');
      closeCart();
      // Phase 2: chỉ loại các món đã mua, giữ món chưa chọn trong giỏ.
      const daMua = new Set(matHangChon.map(i => String(i.ProductId)));
      cart = cart.filter(i => !daMua.has(String(i.ProductId)));
      selectedCartIds.clear();
      currentShippingFee = 25000;
      voucherPreview = null;
      const voucherInput = document.getElementById('checkoutVoucherCode');
      if (voucherInput) voucherInput.value = '';
      updateCartBadge();
      renderCartItems();
      // 011 US2: đặt hàng có thể sinh NHIỀU đơn theo từng shop (data.orders)
      const data = result.data || {};
      const orders = data.orders || [];
      if (orders.length > 0) {
        hienThiHoaDonNhieuDon(orders, paymentMethod);
      } else if (Array.isArray(data.order_ids) && data.order_ids.length > 0) {
        hienThiHoaDon(data.order_ids[0]);
      }
      // Thẻ ngân hàng: tạo URL đã ký rồi chuyển sang cổng VNPay Sandbox.
      // IPN/return sẽ tự đổi đơn Pending → Paid, không cần seller bấm nút.
      if (paymentMethod === 'Card' && orders.length > 0) {
        const bankCode = document.getElementById('cardBankCode')?.value || 'VNBANK';
        await batDauThanhToanVNPay(orders.map(o => o.order_id), bankCode);
      }
    } else {
      showToast('❌ ' + result.message);
    }
  } catch (e) {
    showToast('❌ Lỗi hệ thống khi đặt hàng!');
    console.error(e);
  }
}
// ─── RENDER GIAO DIỆN GIỎ HÀNG ─────────────────────────────────────────────
// ── 005 US3: hóa đơn sau thanh toán + mở lại từ lịch sử ──
// ── 011 US2: hóa đơn NHIỀU đơn (tách theo shop) sau khi đặt hàng ──
async function hienThiHoaDonNhieuDon(orders, paymentMethod) {
  const box = document.getElementById('invoiceContent');
  if (!box) return;
  const tongChung = orders.reduce((s, o) => s + (Number(o.total) || 0), 0);
  const qr = paymentMethod === 'Bank'
    ? taoKhoiQrNganHang(tongChung, orders.map(o => o.order_id)) : '';
  box.innerHTML = `
    <div style="font-size:13px; line-height:1.9;">
      <div style="font-weight:700; margin-bottom:6px;">Đơn hàng đã tách theo từng shop:</div>
      ${orders.map(o => `
        <div style="display:flex; justify-content:space-between; gap:8px;
                    border-bottom:1px solid var(--border); padding:6px 0;">
          <span>🧾 Đơn #${o.order_id} — <b>${escHtml(o.store_name || ('Shop #' + o.store_id))}</b></span>
          <span style="font-weight:600;">${Number(o.total || 0).toLocaleString('vi-VN')}đ</span>
        </div>`).join('')}
      <div style="display:flex; justify-content:space-between; font-weight:bold; font-size:15px; margin-top:10px;">
        <span>Tổng cộng (${orders.length} đơn):</span>
        <span style="color:var(--red);">${tongChung.toLocaleString('vi-VN')}đ</span>
      </div>
    </div>
    ${qr}`;
  document.getElementById('invoiceModal').classList.add('show');
}
// ── VNPay Sandbox: QR + thẻ ngân hàng hosted ──────────────────────────────
async function batDauThanhToanVNPay(orderIds, bankCode) {
  try {
    const res = await fetch('/api/thanh-toan/vnpay/create-url', {
      method : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body   : JSON.stringify({ order_ids: orderIds, bank_code: bankCode })
    });
    const result = await res.json();
    if (!result.status || !result.data?.payment_url) {
      showToast('❌ ' + (result.message || 'Không thể tạo URL thanh toán VNPay!'));
      return;
    }
    showToast('🔄 Đang chuyển đến cổng thanh toán VNPay Sandbox...');
    window.location.href = result.data.payment_url;
  } catch (e) {
    showToast('❌ Lỗi kết nối cổng thanh toán VNPay!');
    console.error(e);
  }
}

// Đổi thành tài khoản thật của bạn. bankId xem tại https://api.vietqr.io/v2/banks (cột "code")
const BANK_HET_HAN_PHUT = 30; // phải khớp POBBY_BANK_TTL_MINUTES ở server
const BANK_CONFIG = {
  bankId: 'MB',
  accountNo: '0523067705',
  accountName: 'Tran Ngoc Minh Thien',
  prefix: 'POBBY'
};

function taoKhoiQrNganHang(soTien, orderIds) {
  const tien = Math.round(Number(soTien) || 0);
  const noiDung = `${BANK_CONFIG.prefix} ${orderIds.join(' ')}`;
  const url = `https://img.vietqr.io/image/${BANK_CONFIG.bankId}-${BANK_CONFIG.accountNo}-compact2.png`
    + `?amount=${tien}`
    + `&addInfo=${encodeURIComponent(noiDung)}`
    + `&accountName=${encodeURIComponent(BANK_CONFIG.accountName)}`;
  return `
    <div style="margin-top:14px; padding:12px; border:1px dashed var(--border);
                border-radius:10px; text-align:center;">
      <div style="font-weight:700; margin-bottom:8px;">📲 Quét mã để chuyển khoản</div>
      <img src="${url}" alt="QR chuyển khoản" style="max-width:260px; width:100%;">
      <div style="font-size:12px; line-height:1.7; margin-top:8px; text-align:left;">
        Ngân hàng: <b>${escHtml(BANK_CONFIG.bankId)}</b><br>
        Số tài khoản: <b>${escHtml(BANK_CONFIG.accountNo)}</b><br>
        Chủ tài khoản: <b>${escHtml(BANK_CONFIG.accountName)}</b><br>
        Số tiền: <b style="color:var(--red);">${tien.toLocaleString('vi-VN')}đ</b><br>
        Nội dung: <b style="color:var(--red);">${escHtml(noiDung)}</b>
      </div>
      <div style="font-size:11px; color:var(--text-muted); margin-top:6px;">
        Vui lòng giữ nguyên nội dung để shop đối soát. Đơn sẽ được xác nhận sau khi nhận được tiền. Đơn chưa thanh toán sẽ tự hủy sau ${BANK_HET_HAN_PHUT} phút.
      </div>
    </div>`;
}

async function hienThiHoaDon(orderId) {
  try {
    const res = await fetch(`/api/don-hang/hoa-don/${orderId}`);
    const result = await res.json();
    if (!result.status) {
      showToast('❌ ' + (result.message || 'Không thể tải hóa đơn!'));
      return;
    }
    const d = result.data;
    const items = d.Items || d.items || [];
    const box = document.getElementById('invoiceContent');
    if (box) {
      box.innerHTML = `
        <div style="font-size:13px; line-height:1.8;">
          <div><b>Mã đơn:</b> #${d.OrderId}</div>
          <div><b>Trạng thái:</b> ${escHtml(d.Status)}</div>
          <div><b>Người nhận:</b> ${escHtml(d.ReceiverName)} — ${escHtml(d.ReceiverPhone)}</div>
          <div><b>Địa chỉ:</b> ${escHtml(d.ShippingAddress)}</div>
          <div><b>Thanh toán:</b> ${escHtml(d.PaymentMethod)}</div>
          <hr style="border:none; border-top:1px solid var(--border); margin:10px 0;">
          ${items.map(it => `
            <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
              <span>${escHtml(it.ProductName || it.product_name)} × ${it.Quantity || it.quantity}</span>
              <span>${Number(it.TotalPrice || it.total_price || 0).toLocaleString('vi-VN')}đ</span>
            </div>`).join('')}
          <hr style="border:none; border-top:1px solid var(--border); margin:10px 0;">
          <div style="display:flex; justify-content:space-between;"><span>Tạm tính:</span><span>${Number(d.SubTotal || 0).toLocaleString('vi-VN')}đ</span></div>
          <div style="display:flex; justify-content:space-between;"><span>Phí ship:</span><span>${Number(d.ShippingFee || 0).toLocaleString('vi-VN')}đ</span></div>
          <div style="display:flex; justify-content:space-between;"><span>Giảm giá:</span><span>-${Number(d.DiscountAmount || 0).toLocaleString('vi-VN')}đ</span></div>
          
                   <div style="display:flex; justify-content:space-between; font-weight:bold; font-size:15px; margin-top:6px;"><span>Tổng cộng:</span><span style="color:var(--red);">${Number(d.TotalAmount || 0).toLocaleString('vi-VN')}đ</span></div>
          ${d.PaymentMethod === 'Bank' && d.Status === 'Pending'
          ? taoKhoiQrNganHang(d.TotalAmount, [d.OrderId]) : ''}
        
        </div>`;
      document.getElementById('invoiceModal').classList.add('show');
    }
  } catch (e) {
    showToast('❌ Lỗi tải hóa đơn!');
  }
}
function renderCartItems() {
  const container = document.getElementById('cartItemsList');

  if (!cart || cart.length === 0) {
    selectedCartIds.clear();
    daBoChonIds.clear();
    container.innerHTML = `
      <div style="text-align:center; padding:40px 20px; color:var(--text-muted);">
        <div style="font-size:40px; margin-bottom:10px;">🛒</div>
        <p>Giỏ hàng của bạn đang trống</p>
      </div>`;
    document.getElementById('cartSubtotalText').textContent = '0đ';
    document.getElementById('cartTotalText').textContent    = '0đ';
    capNhatNutThanhToan(false);
    return;
  }

  // Phase 2: header Chọn tất cả + số món đã chọn (tổng tiền chỉ tính món được tick).
  const matHangChonHeader = getSelectedCartItems();
  const tatCaChon = cart.length > 0 && matHangChonHeader.length === cart.length;
  const headerChonTatCa = `
    <label style="display:flex; align-items:center; gap:8px; padding:8px 0;
                  font-size:14px; font-weight:700; cursor:pointer;
                  border-bottom:1px solid var(--border);">
      <input type="checkbox" ${tatCaChon ? 'checked' : ''}
        onchange="toggleSelectAllCart(this.checked)"
        style="width:18px; height:18px; cursor:pointer;">
      Chọn tất cả (đã chọn ${matHangChonHeader.length}/${cart.length})
    </label>`;

  container.innerHTML = headerChonTatCa + cart.map(item => `
    <div style="display:flex; gap:12px; padding:12px 0;
                border-bottom:1px solid var(--border); align-items:flex-start;">
      <!-- Phase 2: tick chọn món để thanh toán (không đổi số lượng/xóa) -->
      <input type="checkbox" ${selectedCartIds.has(String(item.ProductId)) ? 'checked' : ''}
        onchange="toggleCartItemSelection(${item.ProductId})"
        title="Chọn sản phẩm để thanh toán"
        style="width:18px; height:18px; margin-top:4px; cursor:pointer; flex-shrink:0;">

      <!-- Emoji sản phẩm -->
      <div style="width:60px;height:60px;flex-shrink:0;">
        ${
          item.ImageUrl
            ? `<img src="/static/${escHtml(item.ImageUrl)}"
                    style="width:60px;
                          height:60px;
                          object-fit:cover;
                          border-radius:8px;">`
            : escHtml(item.Emoji || '📦')
        }
      </div>
      <!-- Tên + điều chỉnh số lượng -->
      <div style="flex:1; min-width:0;">
        <div style="font-weight:600; font-size:14px; margin-bottom:4px;
                    white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
          ${escHtml(item.ProductName || 'Sản phẩm #' + item.ProductId)}
        </div>
        <div style="font-size:13px; color:var(--text-muted); margin-bottom:8px;">
          ${Number(item.UnitPrice).toLocaleString('vi-VN')}đ / sản phẩm
        </div>

        <!-- Nút tăng / giảm số lượng -->
        <div style="display:flex; align-items:center; gap:8px;">
          <button onclick="changeCartQty(${item.ProductId}, ${item.Quantity - 1})"
            style="width:28px; height:28px; border-radius:6px; border:1px solid var(--border);
                   background:var(--bg); cursor:pointer; font-size:16px; font-weight:700;
                   display:flex; align-items:center; justify-content:center;">−</button>

          <span style="min-width:24px; text-align:center; font-weight:700;">
            ${item.Quantity}
          </span>

          <button onclick="changeCartQty(${item.ProductId}, ${item.Quantity + 1})"
            style="width:28px; height:28px; border-radius:6px; border:1px solid var(--border);
                   background:var(--bg); cursor:pointer; font-size:16px; font-weight:700;
                   display:flex; align-items:center; justify-content:center;">+</button>
        </div>
      </div>

      <!-- Tổng tiền + nút xóa -->
      <div style="display:flex; flex-direction:column; align-items:flex-end; gap:8px; flex-shrink:0;">
        <div style="font-weight:700; color:var(--red); font-size:15px;">
          ${Number(item.Quantity * item.UnitPrice).toLocaleString('vi-VN')}đ
        </div>
        <button onclick="xoaKhoiGio(${item.ProductId})"
          style="background:none; border:none; color:var(--text-muted);
                 cursor:pointer; font-size:18px; line-height:1;"
          title="Xóa sản phẩm">🗑️</button>
      </div>
    </div>
  `).join('');

  const matHangChon = getSelectedCartItems();
  const subtotal = matHangChon.reduce((s, i) => s + i.Quantity * i.UnitPrice, 0);
  document.getElementById('cartSubtotalText').textContent =
    subtotal.toLocaleString('vi-VN') + 'đ';
  document.getElementById('cartTotalText').textContent =
    subtotal.toLocaleString('vi-VN') + 'đ';
  capNhatNutThanhToan(matHangChon.length > 0);
}

// ─── Phase 2: helpers chọn món trong giỏ ────────────────────
function layIdGioHang(item) {
  return String(item.ProductId ?? item.product_id ?? item.id);
}

function getSelectedCartItems() {
  return (cart || []).filter(item => selectedCartIds.has(layIdGioHang(item)));
}

function dongBoLuaChonGioHang() {
  const hienCo = new Set((cart || []).map(layIdGioHang));
  for (const id of [...selectedCartIds]) {
    if (!hienCo.has(id)) selectedCartIds.delete(id);
  }
  for (const id of [...daBoChonIds]) {
    if (!hienCo.has(id)) daBoChonIds.delete(id);
  }
  // Món mới vào giỏ được tick sẵn, trừ món user đã bỏ chọn.
  (cart || []).forEach(item => {
    const id = layIdGioHang(item);
    if (!daBoChonIds.has(id)) selectedCartIds.add(id);
  });
}

function toggleCartItemSelection(productId) {
  const id = String(productId);
  if (selectedCartIds.has(id)) {
    selectedCartIds.delete(id);
    daBoChonIds.add(id);
  } else {
    selectedCartIds.add(id);
    daBoChonIds.delete(id);
  }
  renderCartItems();
}

function toggleSelectAllCart(chon) {
  if (chon) {
    (cart || []).forEach(item => selectedCartIds.add(layIdGioHang(item)));
    daBoChonIds.clear();
  } else {
    selectedCartIds.clear();
    (cart || []).forEach(item => daBoChonIds.add(layIdGioHang(item)));
  }
  renderCartItems();
}

function capNhatNutThanhToan(coTheDat) {
  const nut = document.getElementById('btnCheckoutTrigger');
  if (!nut) return;
  nut.disabled = !coTheDat;
  nut.style.opacity = coTheDat ? '1' : '0.5';
  nut.style.cursor = coTheDat ? 'pointer' : 'not-allowed';
}
async function xoaToanBoGio() {
  if (!currentUser) {
    showToast('⚠️ Vui lòng đăng nhập!');
    return;
  }
  // Giỏ rỗng vẫn gọi API để backend trả thông báo (TC-174), không hỏi xác nhận.
  if (cart && cart.length > 0 && !confirm('Xóa toàn bộ sản phẩm trong giỏ hàng?')) return;
  try {
    const res    = await fetch('/api/gio-hang/xoa-tat-ca', { method: 'POST' });
    const result = await res.json();
    if (result.status) {
      cart = [];
      selectedCartIds.clear();
      daBoChonIds.clear();
      updateCartBadge();
      renderCartItems();
      showToast('🗑️ ' + (result.message || 'Đã xóa toàn bộ giỏ hàng!'));
    } else {
      showToast('❌ ' + (result.message || 'Không thể xóa giỏ hàng!'));
    }
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}
// ─── Xóa 1 sản phẩm khỏi giỏ ────────────────────────────────
async function xoaKhoiGio(productId) {
  if (!currentUser) return;
  try {
    const res    = await fetch('/api/gio-hang/xoa', {
      method : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body   : JSON.stringify({
        UserId   : currentUser.ma_user || currentUser.UserId,
        ProductId: productId
      })
    });
    const result = await res.json();
    if (result.status) {
      await loadCartFromServer();
      renderCartItems();
      showToast('🗑️ Đã xóa sản phẩm khỏi giỏ hàng!');
    } else {
      showToast('❌ ' + result.message);
    }
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}

// ─── Tăng/giảm số lượng ──────────────────────────────────────
async function changeCartQty(productId, newQty) {
  if (!currentUser) return;

  // Phase 1: chỉ chấp nhận số nguyên (chặn thập phân/chữ)
  const soLuong = Number(newQty);
  if (!Number.isInteger(soLuong) || soLuong < 0) {
    showToast('⚠️ Số lượng không hợp lệ!');
    return;
  }

  // Nếu newQty = 0 → xóa luôn
  if (soLuong === 0) {
    if (!confirm('Xóa sản phẩm này khỏi giỏ hàng?')) return;
    await xoaKhoiGio(productId);
    return;
  }

  try {
    const res    = await fetch('/api/gio-hang/cap-nhat', {
      method : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body   : JSON.stringify({
        UserId   : currentUser.ma_user || currentUser.UserId,
        ProductId: productId,
        Quantity : soLuong
      })
    });
    const result = await res.json();
    if (result.status) {
      await loadCartFromServer();
      renderCartItems();
    } else {
      showToast('❌ ' + result.message);
    }
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}

// Bật/tắt khung giỏ hàng
function openCart() {
    document.getElementById('cartOverlay').classList.add('show');
    renderCartItems(); // Vẽ lại mỗi khi mở lên
}

function closeCart() {
    document.getElementById('cartOverlay').classList.remove('show');
}
let storeTinhMap = {};   // { storeId: "Tên tỉnh của shop" }
const PHI_SHIP_CUNG_TINH = 25000;
const PHI_SHIP_KHAC_TINH = 40000;
const chuanHoaTinh = s => {
  let t = String(s || '').toLowerCase().trim();
  t = t.replace(/\./g, ' ')                       // "tp. hcm" → "tp  hcm"
       .replace(/^(thành phố|thanh pho|tỉnh|tinh|tp)\s+/, '')
       .replace(/\s+/g, ' ').trim();
  if (t === 'hcm' || t === 'hồ chí minh' || t === 'sài gòn') return 'hồ chí minh';
  if (t === 'hn' || t === 'hà nội') return 'hà nội';
  return t;
};

function layStoreIdsDaChon() {
  return [...new Set(getSelectedCartItems()
    .map(i => i.StoreId).filter(id => id !== undefined && id !== null))];
}

async function taiTinhCacShop() {
  const ids = layStoreIdsDaChon();
  if (!ids.length) return;
  try {
    const res = await fetch('/api/stores/dia-chi?ids=' + ids.join(','));
    const r = await res.json();
    if (r.status) storeTinhMap = r.data || {};
  } catch (e) {
    console.error('Lỗi tải tỉnh của shop:', e);
  }
}

// Mỗi shop: cùng tỉnh người nhận = 25k, khác tỉnh (hoặc shop chưa có địa chỉ) = 40k
function tinhPhiShip(tenTinh) {
  const ids = layStoreIdsDaChon();
  if (!ids.length) return PHI_SHIP_CUNG_TINH;
  if (!tenTinh) return PHI_SHIP_CUNG_TINH * ids.length; // chưa chọn tỉnh
  return ids.reduce((tong, id) =>
    tong + (chuanHoaTinh(storeTinhMap[id]) === chuanHoaTinh(tenTinh)
      ? PHI_SHIP_CUNG_TINH : PHI_SHIP_KHAC_TINH), 0);
}

function moTaPhiShip(tenTinh) {
  if (!tenTinh) return 'Phí vận chuyển (chọn tỉnh để tính):';
  const ids = layStoreIdsDaChon();
  const soCung = ids.filter(id =>
    chuanHoaTinh(storeTinhMap[id]) === chuanHoaTinh(tenTinh)).length;
  if (soCung === ids.length) return 'Phí vận chuyển cùng tỉnh:';
  if (soCung === 0) return 'Phí vận chuyển khác tỉnh:';
  return 'Phí vận chuyển (theo từng shop):';
}

const PROVINCE_API = 'https://provinces.open-api.vn/api/v2';
let provincesCache = null;
const wardsCache = {};
async function layDanhSachTinh() {
  if (!provincesCache) {
    const res = await fetch(PROVINCE_API + '/p/');
    provincesCache = await res.json();
  }
  return provincesCache;
}

async function layDanhSachPhuong(code) {
  if (!wardsCache[code]) {
    const res = await fetch(`${PROVINCE_API}/p/${code}?depth=2`);
    const data = await res.json();
    wardsCache[code] = data.wards || [];
  }
  return wardsCache[code];
}

// Nạp tỉnh vào <select>, chọn sẵn theo TÊN (nếu có)
async function napTinh(selId, wardId = null, tenChon = '') {
  const sel = document.getElementById(selId);
  if (!sel) return;
  try {
    const ds = await layDanhSachTinh();
    sel.innerHTML = '<option value="">-- Chọn tỉnh/thành phố --</option>' +
      ds.map(p => `<option value="${p.code}" data-name="${escHtml(p.name)}"
        ${p.name === tenChon ? 'selected' : ''}>${escHtml(p.name)}</option>`).join('');
  } catch (e) {
    showToast('❌ Không tải được danh sách tỉnh/thành!');
  }
  if (wardId) {
    const w = document.getElementById(wardId);
    if (w) { w.innerHTML = '<option value="">-- Chọn phường/xã --</option>'; w.disabled = true; }
  }
}

// Nạp phường theo tỉnh đang chọn trong <select> tỉnh
async function napPhuong(provId, wardId, tenChon = '') {
  const code = document.getElementById(provId)?.value;
  const w = document.getElementById(wardId);
  if (!w) return;
  w.innerHTML = '<option value="">-- Chọn phường/xã --</option>';
  w.disabled = true;
  if (!code) return;
  w.innerHTML = '<option value="">⏳ Đang tải...</option>';
  try {
    const ds = await layDanhSachPhuong(code);
    w.innerHTML = '<option value="">-- Chọn phường/xã --</option>' +
      ds.map(x => `<option value="${x.code}" data-name="${escHtml(x.name)}"
        ${x.name === tenChon ? 'selected' : ''}>${escHtml(x.name)}</option>`).join('');
    w.disabled = false;
  } catch (e) {
    w.innerHTML = '<option value="">-- Chọn phường/xã --</option>';
    showToast('❌ Không tải được danh sách phường/xã!');
  }
}

function tenDaChon(selId) {
  return document.getElementById(selId)?.selectedOptions[0]?.dataset.name || '';
}

// Tách "12 Nguyễn Huệ, Bến Nghé, TP Hồ Chí Minh" → {street, ward, province}
function tachDiaChi(s) {
  const p = (s || '').split(',').map(x => x.trim()).filter(Boolean);
  if (p.length >= 3) {
    return { street: p.slice(0, -2).join(', '), ward: p[p.length - 2], province: p[p.length - 1] };
  }
  return { street: s || '', ward: '', province: '' };
}

// Ghép địa chỉ từ 3 ô trong hồ sơ
function layDiaChiProfile() {
  const street = (document.getElementById('editStreet')?.value || '').trim();
  return [street, tenDaChon('editWard'), tenDaChon('editProvince')].filter(Boolean).join(', ');
}

async function doiTinhProfile() {
  await napPhuong('editProvince', 'editWard');
  kiemTraThayDoiProfile();
}
async function loadProvinces() {
  const sel = document.getElementById('chkBuyerCity');
  if (!sel) return;
  if (!provincesCache) {
    try {
      const res = await fetch(PROVINCE_API + '/p/');
      provincesCache = await res.json();
    } catch (e) {
      showToast('❌ Không tải được danh sách tỉnh/thành!');
      return;
    }
  }
  sel.innerHTML = '<option value="">-- Chọn tỉnh/thành phố --</option>' +
    provincesCache.map(p =>
      `<option value="${p.code}" data-name="${escHtml(p.name)}">${escHtml(p.name)}</option>`
    ).join('');
  resetWardSelect();
}

function resetWardSelect() {
  const w = document.getElementById('chkWard');
  if (!w) return;
  w.innerHTML = '<option value="">-- Chọn phường/xã --</option>';
  w.disabled = true;
}

async function onProvinceChange() {
  const code = document.getElementById('chkBuyerCity').value;
  resetWardSelect();
  recalcOrderTotal();               // đổi tỉnh → tính lại phí ship
  if (!code) return;

  const w = document.getElementById('chkWard');
  w.innerHTML = '<option value="">⏳ Đang tải...</option>';
  try {
    if (!wardsCache[code]) {
      const res = await fetch(`${PROVINCE_API}/p/${code}?depth=2`);
      const data = await res.json();
      wardsCache[code] = data.wards || [];
    }
    w.innerHTML = '<option value="">-- Chọn phường/xã --</option>' +
      wardsCache[code].map(x =>
        `<option value="${x.code}" data-name="${escHtml(x.name)}">${escHtml(x.name)}</option>`
      ).join('');
    w.disabled = false;
  } catch (e) {
    resetWardSelect();
    showToast('❌ Không tải được danh sách phường/xã!');
  }
}

function getSelectedProvinceName() {
  const s = document.getElementById('chkBuyerCity');
  return s?.selectedOptions[0]?.dataset.name || '';
}
function getSelectedWardName() {
  const s = document.getElementById('chkWard');
  return s?.selectedOptions[0]?.dataset.name || '';
}
function getSoShopTrongGio() {
  // Phase 2: phí ship tính theo shop của các món ĐƯỢC CHỌN.
  const cacStoreId = getSelectedCartItems()
    .map(item => item.StoreId).filter(sid => sid !== undefined && sid !== null);
  return new Set(cacStoreId).size;
}

function recalcOrderTotal() {
  const tenTinh = getSelectedProvinceName();
  currentShippingFee = tinhPhiShip(tenTinh);

  document.getElementById('shippingNote').textContent = moTaPhiShip(tenTinh);
  document.getElementById('shippingFeeDisplay').textContent =
    currentShippingFee.toLocaleString('vi-VN') + 'đ';
  updateCheckoutSummary();
}

function updateCheckoutSummary() {
  const subtotalLocal=getSelectedCartItems().reduce((sum,item)=>sum+(item.Quantity*item.UnitPrice),0);
  const subtotal=voucherPreview?.Subtotal ?? subtotalLocal;
  const discount=voucherPreview?.DiscountAmount ?? 0;
  const total=Math.max(0,subtotal+currentShippingFee-discount);
  document.getElementById('checkoutSubtotalText').textContent=subtotal.toLocaleString('vi-VN')+'đ';
  document.getElementById('checkoutShipText').textContent=currentShippingFee.toLocaleString('vi-VN')+'đ';
  const de=document.getElementById('checkoutDiscountText'); if(de)de.textContent='-'+discount.toLocaleString('vi-VN')+'đ';
  document.getElementById('checkoutTotalText').textContent=total.toLocaleString('vi-VN')+'đ';
  const se=document.getElementById('voucherApplyStatus');
  if(se&&voucherPreview){se.style.display='block';se.textContent='✓ Voucher hợp lệ — giảm '+discount.toLocaleString('vi-VN')+'đ';}
}
async function applyCheckoutVoucher(){
  const code=(document.getElementById('checkoutVoucherCode')?.value||'').trim();
  if(!code){voucherPreview=null;updateCheckoutSummary();showToast('⚠️ Vui lòng nhập mã voucher!');return;}
  const items=getSelectedCartItems().map(i=>({ProductId:i.ProductId,Quantity:i.Quantity}));
  try{
    const res=await fetch('/api/voucher/kiem-tra',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({voucherCode:code,Items:items})});
    const result=await res.json();
    if(!result.status){voucherPreview=null;updateCheckoutSummary();showToast('❌ '+result.message);return;}
    voucherPreview=result.data;updateCheckoutSummary();showToast('🎟️ '+result.message);
  }catch(e){showToast('❌ Không thể kiểm tra voucher!');}
}
function clearCheckoutVoucher(){const i=document.getElementById('checkoutVoucherCode');if(i)i.value='';voucherPreview=null;updateCheckoutSummary();}
function togglePaymentDetails(val) {
  // Phase 2: phương thức lạ → hiện cảnh báo unsupported, ẩn mọi QR/hướng dẫn.
  const laHoTro = CAC_PHUONG_THUC_HO_TRO.includes(val);
  const canhBao = document.getElementById('paymentUnsupportedNote');
  if (canhBao) canhBao.style.display = laHoTro ? 'none' : 'block';
  document.getElementById('bankDetailsBlock').style.display = (laHoTro && val === 'Bank') ? 'block' : 'none';
  document.getElementById('momoBlock').style.display        = (laHoTro && val === 'Momo') ? 'block' : 'none';
  const cardBlock = document.getElementById('cardDetailsBlock');
  if (cardBlock) cardBlock.style.display = (laHoTro && val === 'Card') ? 'block' : 'none';
}

async function openCheckoutModal() {
  if (!currentUser) {
    showToast('⚠️ Vui lòng đăng nhập để đặt hàng!');
    openAuthModal();
    return;
  }
  if (!cart || cart.length === 0) {
    showToast('⚠️ Giỏ hàng đang trống!');
    return;
  }
  // Phase 2: chặn checkout khi chưa tick món nào.
  const matHangChon = getSelectedCartItems();
  if (matHangChon.length === 0) {
    showToast('⚠️ Vui lòng chọn ít nhất một sản phẩm để thanh toán!');
    return;
  }

  // Điền thông tin mặc định từ user
document.getElementById('chkName').value    = currentUser.ten_user || '';
document.getElementById('chkPhone').value   = currentUser.sdt || '';
document.getElementById('chkAddress').value = '';
loadProvinces();

  // Tóm tắt giỏ hàng — Phase 2: nhóm món ĐƯỢC CHỌN theo từng shop.
  const summaryEl = document.getElementById('checkoutCartSummary');
  const nhomTheoShop = {};
  matHangChon.forEach(item => {
    const tenShop = item.StoreName || ('Shop #' + (item.StoreId ?? '?'));
    (nhomTheoShop[tenShop] = nhomTheoShop[tenShop] || []).push(item);
  });
  summaryEl.innerHTML = Object.entries(nhomTheoShop).map(([tenShop, nhom]) => `
    <div style="font-weight:700; padding:6px 0 2px;">🏪 ${escHtml(tenShop)}</div>
    ${nhom.map(item => `
      <div style="display:flex; justify-content:space-between; padding:4px 0 4px 12px; border-bottom:1px solid var(--border); font-size:12px;">
        <span>${escHtml(item.ProductName)} x${item.Quantity}</span>
        <span style="font-weight:600;">${(item.Quantity * item.UnitPrice).toLocaleString('vi-VN')}đ</span>
      </div>`).join('')}
  `).join('');

await taiTinhCacShop();
  recalcOrderTotal();

  document.getElementById('checkoutModal').classList.add('show');


}
// ==========================================\r\n// LỊCH SỬ ĐƠN HÀNG\r\n// ==========================================

let allUserOrders = []; // Cache đơn hàng của user

const ORDER_STATUS_CONFIG = {
    'Paid'     : { label: 'Đã thanh toán', cls: 'status-confirmed', icon: '💰' },
  'Pending'  : { label: 'Chờ duyệt',   cls: 'status-pending',   icon: '🕐' },
  'Confirmed': { label: 'Đã xác nhận', cls: 'status-confirmed', icon: '✅' },
  'Shipping' : { label: 'Đang giao',   cls: 'status-shipping',  icon: '🚚' },
  'Completed': { label: 'Hoàn thành',  cls: 'status-done',      icon: '🏁' },
  'Cancelled': { label: 'Đã hủy',      cls: 'status-cancelled', icon: '❌' },
};

// Phase 3: nhãn phương thức thanh toán hiển thị trong lịch sử đơn
const PAYMENT_LABEL = {
  COD : 'Thanh toán khi nhận hàng (COD)',
  Bank: 'Chuyển khoản ngân hàng',
  VNPay: 'VNPay QR (Sandbox)',
  Card: 'Thẻ ngân hàng qua VNPay',
};

// Mở modal lịch sử đơn hàng
async function openOrderHistoryModal() {
  if (!currentUser) {
    showToast('⚠️ Vui lòng đăng nhập!');
    openAuthModal();
    return;
  }
  document.getElementById('orderHistoryModal').classList.add('show');
  document.getElementById('historyFilterStatus').value = 'all';
  await loadUserOrders();
}

// Tải đơn hàng từ API
async function loadUserOrders() {
  const container = document.getElementById('orderHistoryContent');
  container.innerHTML = `
    <div style="text-align:center; padding:30px; color:var(--text-muted);">
      ⏳ Đang tải lịch sử đơn hàng...
    </div>`;

  try {
    const userId = currentUser.ma_user || currentUser.UserId;
    const res    = await fetch(`/api/don-hang/cua-toi/${userId}`);
    const result = await res.json();

    allUserOrders = result.status ? (result.data || []) : [];
    renderOrderHistoryList(allUserOrders);
  } catch (e) {
    container.innerHTML = `
      <div style="text-align:center; padding:30px; color:var(--red);">
        ❌ Lỗi tải dữ liệu. Vui lòng thử lại!
      </div>`;
  }
}

// Lọc theo trạng thái
function filterOrderHistory() {
  const status   = document.getElementById('historyFilterStatus').value;
  const filtered = status === 'all'
    ? allUserOrders
    : allUserOrders.filter(o => o.Status === status);
  renderOrderHistoryList(filtered);
}

// Render danh sách đơn hàng trong modal
function renderOrderHistoryList(orders) {
  const container = document.getElementById('orderHistoryContent');

  if (!orders || orders.length === 0) {
    container.innerHTML = `
      <div style="text-align:center; padding:40px; color:var(--text-muted);">
        <div style="font-size:40px; margin-bottom:10px;">📭</div>
        <p>Bạn chưa có đơn hàng nào</p>
        <button onclick="closeModal('orderHistoryModal')"
          style="margin-top:10px; background:var(--primary); color:white;
                 border:none; border-radius:8px; padding:8px 20px; cursor:pointer; font-family:inherit;">
          Mua sắm ngay →
        </button>
      </div>`;
    return;
  }

  container.innerHTML = orders.map(o => {
    const s = ORDER_STATUS_CONFIG[o.Status] || { label: o.Status, cls: '', icon: '📦' };
    const createdAt = o.CreatedAt
      ? new Date(o.CreatedAt).toLocaleDateString('vi-VN', {
          day: '2-digit', month: '2-digit', year: 'numeric',
          hour: '2-digit', minute: '2-digit'
        })
      : '—';

    const itemList = (o.Items || []).map(i => `
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;
                  padding:6px 0; border-bottom:1px solid var(--border); font-size:13px; flex-wrap:wrap;">
        <span style="flex:1 1 180px;">${escHtml(i.Emoji || '📦')} ${escHtml(i.ProductName || 'Sản phẩm')}</span>
        <span style="color:var(--text-muted); white-space:nowrap;">
          ${Number(i.UnitPrice || 0).toLocaleString('vi-VN')}đ x${i.Quantity}
        </span>
        <span style="font-weight:600; white-space:nowrap;">
          ${Number(i.TotalPrice || 0).toLocaleString('vi-VN')}đ
        </span>
      </div>
    `).join('');

    return `
      <div style="background:var(--white); border:1px solid var(--border);
                  border-radius:10px; margin-bottom:14px; overflow:hidden;">

        <!-- Header đơn hàng -->
        <div style="display:flex; justify-content:space-between; align-items:center;
                    padding:10px 14px; background:var(--bg); border-bottom:1px solid var(--border);">
          <div style="display:flex; align-items:center; gap:10px;">
            <span style="font-weight:700; font-size:14px;">Đơn #${o.OrderId}</span>
            <span class="badge-status ${s.cls}" style="font-size:11px;">
              ${s.icon} ${s.label}
            </span>
          </div>
          <span style="font-size:12px; color:var(--text-muted);">🕐 ${createdAt}</span>
        </div>

        <!-- Danh sách sản phẩm -->
        <div style="padding:10px 14px;">
          ${itemList || '<div style="color:var(--text-muted); font-size:13px;">Không có sản phẩm</div>'}
        </div>

        <!-- Footer: người nhận + chi tiết tiền -->
        <div style="padding:10px 14px; border-top:1px solid var(--border);
                    display:flex; justify-content:space-between; align-items:flex-end; flex-wrap:wrap; gap:8px;">
          <div style="font-size:12px; color:var(--text-muted); max-width:380px;">
            <div>👤 ${escHtml(o.ReceiverName || '—')} · 📞 ${escHtml(o.ReceiverPhone || '—')}</div>
            <div>📍 ${escHtml(o.ShippingAddress || '—')}</div>
            <div>💳 ${escHtml(PAYMENT_LABEL[o.PaymentMethod] || o.PaymentMethod || '—')}</div>
          </div>
          <div style="text-align:right; font-size:12px; color:var(--text-muted);">
            <div>Tạm tính: <b>${Number(o.SubTotal || 0).toLocaleString('vi-VN')}đ</b></div>
            <div>🚚 Phí ship: <b>${Number(o.ShippingFee || 0).toLocaleString('vi-VN')}đ</b></div>
            ${Number(o.DiscountAmount || 0) > 0
              ? `<div style="color:var(--green);">🎟️ Giảm: <b>-${Number(o.DiscountAmount).toLocaleString('vi-VN')}đ</b></div>`
              : ''}
            <div style="font-size:18px; font-weight:800; color:var(--red); margin-top:4px;">
              ${Number(o.TotalAmount || 0).toLocaleString('vi-VN')}đ
            </div>
          </div>
        </div>

        <!-- Nút hành động nếu có thể hủy -->
        ${o.Status === 'Shipping' ? `
  <button onclick="xacNhanDaNhanHang(${o.OrderId})"
    style="background:var(--green); border:none; color:white; border-radius:6px;
           padding:5px 14px; cursor:pointer; font-family:inherit; font-size:13px; margin-right:8px;">
    ✅ Đã nhận hàng
  </button>` : ''}
        ${(o.Status === 'Pending' || o.Status === 'Paid') ? `
          <div style="padding:8px 14px; border-top:1px solid var(--border); text-align:right; display:flex; gap:8px; justify-content:flex-end;">
            <button onclick="hienThiHoaDon(${o.OrderId})"
              style="background:var(--primary); border:none; color:white;
                     border-radius:6px; padding:5px 14px; cursor:pointer;
                     font-family:inherit; font-size:13px;">
              🧾 Xem hóa đơn
            </button>
            <button onclick="moXacNhanHuyDon(${o.OrderId})"
              style="background:none; border:1px solid var(--border); color:var(--text-muted);
                     border-radius:6px; padding:5px 14px; cursor:pointer;
                     font-family:inherit; font-size:13px;"
              onmouseover="this.style.color='var(--red)'; this.style.borderColor='var(--red)';"
              onmouseout="this.style.color=''; this.style.borderColor='';">
              Hủy đơn hàng
            </button>
          </div>
        ` : `
          <div style="padding:8px 14px; border-top:1px solid var(--border); text-align:right;">
            <button onclick="hienThiHoaDon(${o.OrderId})"
              style="background:none; border:1px solid var(--primary); color:var(--primary);
                     border-radius:6px; padding:5px 14px; cursor:pointer;
                     font-family:inherit; font-size:13px;">
              🧾 Xem hóa đơn
            </button>
          </div>
        `}
      </div>
    `;
  }).join('');
}

// Phase 3: hủy đơn qua modal xác nhận riêng + endpoint /huy (backend kiểm tra)
let donChoHuy = null;

function moXacNhanHuyDon(orderId) {
  donChoHuy = orderId;
  document.getElementById('confirmCancelContent').innerHTML =
    `Bạn có chắc muốn hủy <b>đơn #${orderId}</b> không?<br>` +
    `<span style="font-size:12px; color:var(--text-muted);">` +
    `Chỉ hủy được khi đơn chưa giao hàng. Đơn đã thanh toán sẽ được hoàn tiền vào tài khoản, tồn kho được hoàn lại và bạn nhận thông báo xác nhận.` +
    `</span>`;
  document.getElementById('confirmCancelModal').classList.add('show');
}

async function xacNhanHuyDon() {
  if (donChoHuy == null) return;
  await huyDonHangCuaToi(donChoHuy);
}

// Hủy đơn từ phía khách hàng (chỉ khi Pending — backend kiểm tra trạng thái)
async function huyDonHangCuaToi(orderId) {
  try {
    const res    = await fetch(`/api/don-hang/${orderId}/huy`, { method: 'PUT' });
    const result = await res.json();
    closeModal('confirmCancelModal');
    donChoHuy = null;
    if (result.status) {
      showToast('✅ ' + result.message);
      await loadUserOrders(); // Reload lại
      await taiThongBao();    // Làm mới chuông thông báo
    } else {
      showToast('❌ ' + result.message);
      await loadUserOrders(); // Đồng bộ trạng thái mới nhất từ server
    }
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}

// Phase 3: chuông thông báo persistent sau hủy đơn
async function taiThongBao() {
  const badge = document.getElementById('notifBadge');
  const box   = document.getElementById('notifContent');
  if (!currentUser) {
    if (badge) badge.style.display = 'none';
    return;
  }
  try {
    const res    = await fetch('/api/thong-bao/cua-toi');
    const result = await res.json();
    const list   = result.status ? (result.data || []) : [];
    const chuaDoc = list.filter(n => !n.DaDoc).length;
    if (badge) {
      badge.textContent   = chuaDoc > 99 ? '99+' : chuaDoc;
      badge.style.display = chuaDoc > 0 ? '' : 'none';
    }
    if (box) {
      box.innerHTML = list.length ? list.map(n => `
        <div style="padding:8px 10px; border-bottom:1px solid var(--border); font-size:13px;
                    ${n.DaDoc ? 'opacity:0.65;' : 'font-weight:600;'}">
          <div>${escHtml(n.NoiDung || '')}</div>
          <div style="font-size:11px; color:var(--text-muted); font-weight:400;">
            ${n.CreatedAt ? new Date(n.CreatedAt).toLocaleString('vi-VN') : ''}
          </div>
        </div>
      `).join('') : `<div style="text-align:center; color:var(--text-muted); font-size:13px; padding:16px;">Chưa có thông báo nào</div>`;
    }
  } catch (e) {
    console.error('Lỗi tải thông báo:', e);
  }
}

async function moThongBao() {
  document.getElementById('notifModal').classList.add('show');
  await taiThongBao();
}

async function danhDauThongBaoDaDoc() {
  try {
    await fetch('/api/thong-bao/danh-dau-da-doc', {
      method : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body   : JSON.stringify({})
    });
    await taiThongBao();
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}

function markAllRead() {
  return danhDauThongBaoDaDoc();
}

// Render preview 2 đơn gần nhất ngoài trang chủ
async function renderRecentOrdersPreview() {
  const section   = document.getElementById('orderHistorySection');
  const container = document.getElementById('recentOrdersPreview');
  if (!section || !container || !currentUser) return;

  try {
    const userId = currentUser.ma_user || currentUser.UserId;
    const res    = await fetch(`/api/don-hang/cua-toi/${userId}`);
    const result = await res.json();
    const orders = result.status ? (result.data || []) : [];

    if (orders.length === 0) {
      section.style.display = 'none';
      return;
    }

    section.style.display = 'block';
    const recent = orders.slice(0, 2); // Chỉ hiện 2 đơn gần nhất

    container.innerHTML = recent.map(o => {
      const s = ORDER_STATUS_CONFIG[o.Status] || { label: o.Status, cls: '', icon: '📦' };
      const firstItem = (o.Items || [])[0];
      const moreCount = (o.Items || []).length - 1;

      return `
        <div style="background:var(--white); border:1px solid var(--border);
                    border-radius:8px; padding:10px 14px; margin-bottom:8px;
                    display:flex; justify-content:space-between; align-items:center;
                    cursor:pointer;" onclick="openOrderHistoryModal()">
          <div style="display:flex; align-items:center; gap:10px;">
            <div style="font-size:24px;">${escHtml(firstItem?.Emoji || '📦')}</div>
            <div>
              <div style="font-weight:600; font-size:13px;">
                ${escHtml(firstItem?.ProductName || 'Sản phẩm')}
                ${moreCount > 0 ? `<span style="color:var(--text-muted); font-weight:400;">+${moreCount} sản phẩm khác</span>` : ''}
              </div>
              <div style="font-size:11px; color:var(--text-muted);">
                Đơn #${o.OrderId} · <span class="badge-status ${s.cls}">${s.icon} ${s.label}</span>
              </div>
            </div>
          </div>
          <div style="text-align:right;">
            <div style="font-weight:700; color:var(--red); font-size:14px;">
              ${Number(o.TotalAmount || 0).toLocaleString('vi-VN')}đ
            </div>
            <div style="font-size:11px; color:var(--primary);">Xem chi tiết →</div>
          </div>
        </div>
      `;
    }).join('');
  } catch (e) {
    section.style.display = 'none';
  }
}
// 4 vai trò chuẩn theo seed mới (FR-001): 1=Admin, 2=Quản lý, 3=Seller, 4=Customer
const VAI_TRO_CHUAN = [
  { RoleId: 1, RoleName: 'Admin' },
  { RoleId: 2, RoleName: 'Quản lý' },
  { RoleId: 3, RoleName: 'Seller' },
  { RoleId: 4, RoleName: 'Customer' },
];

// Lấy tên role theo ID — dùng trong renderAdminUsers
function getRoleName(roleId) {
  const r = VAI_TRO_CHUAN.find(r => r.RoleId === roleId);
  return r ? r.RoleName : `Vai trò #${roleId}`;
}

// Lấy class badge theo ID — có thể mở rộng sau
function getRoleCls(roleId) {
  if (roleId === 1 || roleId === 2) return 'role-admin';
  if (roleId === 3) return 'role-seller';
  return 'role-customer'; // mặc định
}

// ─── RENDER BẢNG QUẢN LÝ TÀI KHOẢN (ĐỘNG) ───────────────────

// ─── MỞ MODAL CHỈNH SỬA USER — DROPDOWN VAI TRÒ TĨNH ─────────
async function openEditUserModal(ma_user, ten_user, ma_nhom_quyen, currentStatus = 'active', sdt = '', dia_chi = '') {
  document.getElementById('editUserId').value = ma_user;
  document.getElementById('editUserInfo').innerHTML =
    '<div style="font-weight:700;">' + escHtml(ten_user || '') + '</div><div style="font-size:12px;color:var(--text-muted);">ID: #' + ma_user + '</div>';
  document.getElementById('editUserName').value = ten_user || '';
  document.getElementById('editUserAddress').value = dia_chi || '';
  document.getElementById('editUserPhone').value = sdt || '';
  document.getElementById('editUserRoleReadonly').value = getRoleName(ma_nhom_quyen);
  document.getElementById('editUserStatus').value = currentStatus;
  document.getElementById('adminUserModal').classList.add('show');
}
async function renderUserRoleFilter() {
  const select = document.getElementById('userRoleFilter');
  if (!select) return;
  select.innerHTML = `<option value="all">Tất cả vai trò</option>` +
    VAI_TRO_CHUAN.map(r => `<option value="${r.RoleName}">${r.RoleName}</option>`).join('');
}
async function xacNhanXoaQuanLy(ma_user, ten_user) {
  if (!confirm(`Xóa tài khoản Quản lý "${ten_user || '#' + ma_user}"?\nHành động này không thể hoàn tác.`)) return;
  try {
    const res    = await fetch('/api/quan-ly/' + ma_user, { method: 'DELETE' });
    const result = await res.json();
    showToast((result.status ? '✅ ' : '❌ ') + (result.message || ''));
    if (result.status) renderAdminUsers();
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}
function xacNhanKhoaQuanLy(ma_user, trang_thai_moi, ten_user) {
  const hanhDong = trang_thai_moi === 'banned' ? 'Khóa' : 'Mở khóa';
  if (!confirm(hanhDong + ' tài khoản Quản lý "' + (ten_user || '#' + ma_user) + '"?')) return;
  capNhatTrangThaiNhanh(ma_user, trang_thai_moi);
}
function xacNhanKhoaAdminTaiKhoan(ma_user, trang_thai_moi, ten_user) {
  const hanhDong = trang_thai_moi === 'banned' ? 'Khóa' : 'Mở khóa';
  if (!confirm(hanhDong + ' tài khoản "' + (ten_user || '#' + ma_user) + '"?')) return;
  capNhatTrangThaiNhanh(ma_user, trang_thai_moi);
}
function xacNhanResetQuanLy(ma_user, ten_user) {
  moModalCapLaiMatKhau(ma_user, ten_user);
}
// ─── LƯU THAY ĐỔI TRẠNG THÁI TÀI KHOẢN ──────────────────────────────────────
// 009 US3: nút Khóa/Mở khóa nhanh trong bảng tài khoản (chỉ Quản lý)

async function capNhatTrangThaiNhanh(ma_user, trang_thai_moi) {
  if (!ma_user) { showToast('⚠️ Thiếu thông tin!'); return; }
  try {
    const res = await fetch(`/api/users/${ma_user}/status`, {
      method : 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body   : JSON.stringify({ status: trang_thai_moi })
    });
    const result = await res.json();
    if (result.status) {
      showToast(trang_thai_moi === 'banned' ? '🔒 Đã khóa tài khoản!' : '🔓 Đã mở khóa tài khoản!');
      renderAdminUsers();
    } else {
      showToast('❌ ' + result.message);
    }
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}

async function handleSaveUserRole() {
  const ma_user = Number(document.getElementById('editUserId').value);
  const newStatus = document.getElementById('editUserStatus').value;
  const ten_user = document.getElementById('editUserName').value.trim();
  const dia_chi = document.getElementById('editUserAddress').value.trim();
  const sdt = document.getElementById('editUserPhone').value.trim();
  if (!ma_user || !ten_user) { showToast('⚠️ Họ tên không được để trống!'); return; }
  try {
    const rInfo = await fetch('/api/quan-ly/' + ma_user, {
      method:'PUT', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({ten_user:ten_user,dia_chi:dia_chi,sdt:sdt})
    });
    const info = await rInfo.json();
    if (!info.status) { showToast('❌ ' + info.message); return; }
    const rStatus = await fetch('/api/users/' + ma_user + '/status', {
      method:'PUT', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({status:newStatus})
    });
    const status = await rStatus.json();
    if (!status.status) { showToast('❌ ' + status.message); return; }
    showToast('✅ Đã cập nhật tài khoản Quản lý!');
    closeModal('adminUserModal');
    renderAdminUsers();
  } catch (e) { showToast('❌ Lỗi kết nối!'); }
}
function moModalCapLaiMatKhau(ma_user = null, ten_user = '') {
  const maUserHienTai = ma_user || document.getElementById('editUserId').value;
  if (!maUserHienTai) { showToast('⚠️ Thiếu thông tin!'); return; }

  document.getElementById('resetUserId').value = maUserHienTai;
  if (ten_user) {
    document.getElementById('resetUserInfo').innerHTML =
      `<div style="font-weight:700;">${escHtml(ten_user)}</div>
       <div style="font-size:12px; color:var(--text-muted);">ID: #${maUserHienTai}</div>`;
  } else if (document.getElementById('editUserInfo')) {
    document.getElementById('resetUserInfo').innerHTML =
      document.getElementById('editUserInfo').innerHTML;
  }
  document.getElementById('resetPasswordResult').style.display = 'none';
  document.getElementById('resetPasswordValue').textContent = '';

  closeModal('adminUserModal');
  document.getElementById('resetPasswordModal').classList.add('show');
}

async function hamCapLaiMatKhau() {
  const ma_user     = document.getElementById('resetUserId').value;

  if (!ma_user) { showToast('⚠️ Thiếu thông tin!'); return; }

  try {
    const res = await fetch('/api/cap-lai-mat-khau', {
      method : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body   : JSON.stringify({ ma_user: Number(ma_user) })
    });
    const result = await res.json();

    if (!result.status) {
      showToast('❌ ' + result.message);
      return;
    }

    // Hiển thị mật khẩu ĐÚNG MỘT LẦN (không lưu biến toàn cục / localStorage)
    document.getElementById('resetPasswordValue').textContent = result.data.mat_khau_moi;
    document.getElementById('resetPasswordResult').style.display = 'block';
    showToast('✅ Đã cấp lại mật khẩu!');
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}

function closeResetPasswordModal() {
  document.getElementById('resetPasswordValue').textContent = '';
  document.getElementById('resetPasswordResult').style.display = 'none';
  closeModal('resetPasswordModal');
}

// ─── QUẢN LÝ TÀI KHOẢN QUẢN LÝ ─ ĐÃ GỠ (017: không còn luồng thêm Quản lý trong UI) ────────

async function openProductDetail(productId) {
  const content = document.getElementById('productDetailContent');
  content.innerHTML = `<div style="text-align:center; padding:60px 0; color:var(--text-muted);">⏳ Đang tải...</div>`;
  document.getElementById('productDetailModal').classList.add('show');

  try {
    const res    = await fetch(`/api/products/${productId}`);
    const result = await res.json();

    if (!result.status) {
      content.innerHTML = `<div style="text-align:center; padding:60px 0; color:var(--red);">❌ Không tìm thấy sản phẩm!</div>`;
      return;
    }

    const p = result.data;
    const discountPercent = p.old_price
      ? Math.round((1 - p.price / p.old_price) * 100)
      : 0;

    content.innerHTML = `
      <div style="display:flex; gap:24px; flex-wrap:wrap;">

        <!-- Ảnh sản phẩm -->
        <div style="
            flex:0 0 220px;
            height:220px;
            background:var(--bg);
            border-radius:12px;
            overflow:hidden;
            position:relative;
        ">

          ${
            p.image_url
              ? `<img
                    src="/static/${escHtml(p.image_url)}"
                    alt="${escHtml(p.name)}"
                    style="
                      width:100%;
                      height:100%;
                      object-fit:contain;
                      padding:10px;
                    "
                >`
              : `<div style="
                    width:100%;
                    height:100%;
                    display:flex;
                    align-items:center;
                    justify-content:center;
                    font-size:90px;
                ">
                  ${escHtml(p.emoji || '📦')}
                </div>`
          }

          ${
            discountPercent > 0
              ? `<span style="
                    position:absolute;
                    top:10px;
                    left:10px;
                    background:var(--red);
                    color:white;
                    font-size:12px;
                    font-weight:700;
                    padding:3px 8px;
                    border-radius:6px;
                ">
                    -${discountPercent}%
                </span>`
              : ''
          }

        </div>

        <!-- Thông tin chính -->
        <div style="flex:1; min-width:240px;">
          <h2 style="margin:0 0 6px; font-size:20px;">${escHtml(p.name)}</h2>

          <div style="display:flex; align-items:center; gap:10px; margin-bottom:10px; font-size:13px; color:var(--text-muted); flex-wrap:wrap;">
            <span>Đã bán ${p.sold || 0}</span>
            <span>·</span>
            <span>📁 ${escHtml(p.category_name || '—')}</span>
          </div>

          <!-- Shop -->
          <div style="display:flex; align-items:center; gap:8px; margin-bottom:14px;
                      padding:8px 12px; background:var(--bg); border-radius:8px; font-size:13px;">
            🏪 <b>${escHtml(p.shop || 'Pobby Official')}</b>
          </div>

          <!-- Giá -->
          <div style="margin-bottom:16px;">
            ${p.old_price ? `
              <div style="font-size:14px; color:var(--text-muted); text-decoration:line-through;">
                ${Number(p.old_price).toLocaleString('vi-VN')}đ
              </div>` : ''}
            <div style="font-size:26px; font-weight:800; color:var(--red);">
              ${Number(p.price).toLocaleString('vi-VN')}đ
            </div>
          </div>

          <!-- Tồn kho -->
          <div style="font-size:13px; color:${p.quantity <= 5 ? 'var(--red)' : 'var(--text-secondary)'}; margin-bottom:16px;">
            ${p.quantity > 0
              ? `📦 Còn lại: <b>${p.quantity}</b> sản phẩm`
              : `❌ Hết hàng`}
          </div>

          <!-- Số lượng mua + nút giỏ hàng -->
          <div style="display:flex; align-items:center; gap:12px;">
            <div style="display:flex; align-items:center; border:1px solid var(--border); border-radius:8px;">
              <button onclick="changeDetailQty(-1)"
                style="width:34px; height:34px; border:none; background:none; cursor:pointer; font-size:18px;">−</button>
              <input id="detailQtyInput" type="number" value="1" min="1" max="${p.quantity || 1}"
                style="width:44px; text-align:center; border:none; outline:none; font-weight:700;">
              <button onclick="changeDetailQty(1)"
                style="width:34px; height:34px; border:none; background:none; cursor:pointer; font-size:18px;">+</button>
            </div>
            <button onclick="addToCartFromDetail(${p.id}, ${p.price}, ${p.quantity || 0})"
              class="checkout-btn" style="flex:1; ${p.quantity <= 0 ? 'opacity:0.5; pointer-events:none;' : ''}">
              ${p.quantity > 0 ? '🛒 Thêm vào giỏ hàng' : 'Hết hàng'}
            </button>
          </div>
        </div>
      </div>

      <!-- Mô tả sản phẩm -->
      <div style="margin-top:24px; padding-top:20px; border-top:1px solid var(--border);">
        <h3 style="margin-bottom:10px; font-size:16px;">📝 Mô tả sản phẩm</h3>
        <div style="font-size:14px; line-height:1.7; color:var(--text-secondary); white-space:pre-line;">
          ${escHtml(p.description ? p.description : 'Người bán chưa cập nhật mô tả cho sản phẩm này.')}
        </div>
      </div>
    `;

  } catch (e) {
    content.innerHTML = `<div style="text-align:center; padding:60px 0; color:var(--red);">❌ Lỗi tải dữ liệu sản phẩm!</div>`;
    console.error('Lỗi openProductDetail:', e);
  }
}

// Tăng/giảm số lượng trong modal chi tiết
function changeDetailQty(delta) {
  const input = document.getElementById('detailQtyInput');
  const max   = parseInt(input.max) || 999;
  let value   = parseInt(input.value) || 1;
  value = Math.min(max, Math.max(1, value + delta));
  input.value = value;
}

// Thêm vào giỏ từ trang chi tiết — lấy đúng số lượng người dùng chọn
function addToCartFromDetail(productId, price, maxQty) {
  if (maxQty <= 0) {
    showToast('⚠️ Sản phẩm đã hết hàng!');
    return;
  }
  const qty = parseInt(document.getElementById('detailQtyInput').value) || 1;
  addToCart(productId, qty, price);
  closeModal('productDetailModal');
}
function clearUserFilters() {
  document.querySelectorAll('#filterCatList input[type="checkbox"]').forEach(cb => cb.checked = false);
  document.getElementById('userSearchInput').value = '';
  document.getElementById('priceMin').value = '';
  document.getElementById('priceMax').value = '';

document.getElementById('priceMin').dataset.rawValue = '';
document.getElementById('priceMax').dataset.rawValue = '';
  document.getElementById('chkInStock').checked = false;
  document.getElementById('chkOnSale').checked = false;
  document.getElementById('searchCategorySelect').value = 'all';
  document.getElementById('sortSelect').value = 'default';
    const radioTatCa = document.querySelector('input[name="priceRange"]');
  if (radioTatCa) radioTatCa.checked = true;
  applyUserFilters();
}
// ── DEBOUNCE: tránh gọi filter liên tục khi đang gõ ─────────
let priceDebounceTimer = null;
function chonKhoangGia(min, max) {
  const elMin = document.getElementById('priceMin');
  const elMax = document.getElementById('priceMax');
  elMin.value = min;
  elMin.dataset.rawValue = String(min);
  elMax.value = max;
  elMax.dataset.rawValue = String(max);   // '' = không giới hạn trên
  applyUserFilters();
}
function onPriceInput() {
  clearTimeout(priceDebounceTimer);
  priceDebounceTimer = setTimeout(() => {
    formatPriceInputs();
    // Phase 1: chặn khoảng giá không hợp lệ (min > max) — không lọc sai
    const minRaw = document.getElementById('priceMin')?.dataset.rawValue;
    const maxRaw = document.getElementById('priceMax')?.dataset.rawValue;
    const giaMin = Number(minRaw) || 0;
    const giaMax = (maxRaw === '' || maxRaw === undefined || maxRaw === null)
                     ? Infinity : (Number(maxRaw) || 0);
    if (giaMin > giaMax) {
      showToast('⚠️ Giá tối thiểu không được lớn hơn giá tối đa!');
      return;
    }
    applyUserFilters();
  }, 400); // chờ 400ms sau khi ngừng gõ mới filter
}

// Format hiển thị số có dấu phẩy, nhưng vẫn lưu số thật để filter
function formatPriceInputs() {
  ['priceMin', 'priceMax'].forEach(id => {
    const input = document.getElementById(id);
    if (!input) return;

    // Lấy chỉ các chữ số
    const raw = input.value.replace(/\D/g, '');
    if (!raw) { input.value = ''; input.dataset.rawValue = ''; return; }

    // Format: 19900000 → "19,900,000"
    input.value = Number(raw).toLocaleString('vi-VN');
    // Lưu giá trị thô vào dataset để applyUserFilters đọc
    input.dataset.rawValue = raw;
  });
}
// KHỞI CHẠY GIAO DIỆN MẶC ĐỊNH
loadCategories();
loadProducts();
khoiPhucDangNhap();

// ============================================================
// 004 SELLER — GHI DE SELLER DUNG /api/seller/* (store tu session)
// Hien thi message server + textContent chong XSS (2 lop voi BUS).
// ============================================================
async function renderSellerProducts() {
  const tbody = document.getElementById('tblSellerProductsBody');
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;">Đang tải...</td></tr>';
  try {
    const res = await fetch('/api/seller/san-pham');
    const result = await res.json();
    if (!result.status) {
      tbody.innerHTML = '';
      const tr = document.createElement('tr');
      const td = document.createElement('td');
      td.colSpan = 6;
      td.style.textAlign = 'center';
      td.textContent = result.message || 'Không tải được sản phẩm!';
      tr.appendChild(td);
      tbody.appendChild(tr);
      if (res.status === 403) showToast('❌ ' + (result.message || 'Không có quyền!'));
      return;
    }
    if (!result.data.length) {
      tbody.innerHTML = '';
      const tr = document.createElement('tr');
      const td = document.createElement('td');
      td.colSpan = 6;
      td.style.textAlign = 'center';
      td.textContent = 'Chưa có sản phẩm nào. Hãy thêm sản phẩm đầu tiên!';
      tr.appendChild(td);
      tbody.appendChild(tr);
      return;
    }
    // 013: bộ lọc — ton kho + tu khoa ten, loc client truoc khi vẽ bảng
    const locTonKho = document.getElementById('spFilterStock')?.value || 'all';
    const locTuKhoa = (document.getElementById('spSearchFilter')?.value || '').trim().toLowerCase();
    let listLoc = result.data;
    if (locTonKho !== 'all') {
      listLoc = listLoc.filter(p => {
        const soLuong = Number(p.quantity || 0);
        if (locTonKho === 'in-stock') return soLuong > 5;
        if (locTonKho === 'low-stock') return soLuong >= 1 && soLuong <= 5;
        if (locTonKho === 'out-of-stock') return soLuong === 0;
        return true;
      });
    }
    if (locTuKhoa) listLoc = listLoc.filter(p => (p.name || '').toLowerCase().includes(locTuKhoa));
    if (!listLoc.length) {
      tbody.innerHTML = '';
      const tr = document.createElement('tr');
      const td = document.createElement('td');
      td.colSpan = 6;
      td.style.textAlign = 'center';
      td.textContent = 'Không tìm thấy kết quả';
      tr.appendChild(td);
      tbody.appendChild(tr);
      return;
    }
    tbody.innerHTML = '';
    listLoc.forEach((p) => {
      const tr = document.createElement('tr');
      const tdAnh = document.createElement('td');
      tdAnh.style.textAlign = 'center';
      if (p.image_url) {
        const img = document.createElement('img');
        img.src = '/static/' + p.image_url;
        img.alt = p.name || '';
        img.style.cssText = 'width:60px;height:60px;object-fit:cover;border-radius:8px;border:1px solid #ddd;';
        tdAnh.appendChild(img);
      } else {
        const sp = document.createElement('span');
        sp.style.fontSize = '28px';
        sp.textContent = p.emoji || '📦';
        tdAnh.appendChild(sp);
      }
      tr.appendChild(tdAnh);
      const tdTen = document.createElement('td');
      const bTen = document.createElement('div');
      bTen.style.fontWeight = '600';
      bTen.textContent = p.name || '';
      const dCat = document.createElement('div');
      dCat.style.cssText = 'font-size:11px;color:var(--text-muted);';
      dCat.textContent = p.category_name || '';
      tdTen.appendChild(bTen);
      tdTen.appendChild(dCat);
      tr.appendChild(tdTen);
      const tdGia = document.createElement('td');
      tdGia.style.cssText = 'color:var(--red);font-weight:700;';
      tdGia.textContent = Number(p.price || 0).toLocaleString('vi-VN') + 'đ';
      tr.appendChild(tdGia);
      const tdSl = document.createElement('td');
      tdSl.style.textAlign = 'center';
      tdSl.textContent = p.quantity || 0;
      tr.appendChild(tdSl);
      // 015 FR-024: cột Trạng thái = pill 4 mức (dùng class sẵn có + 1 class mới .status-hidden)
      const tdTrang = document.createElement('td');
      tdTrang.style.textAlign = 'center';
      const pillTrang = document.createElement('span');
      let clsTrang = 'user-status-active', textTrang = 'Đang bán';
      if (!Number(p.is_active)) {
        clsTrang = 'status-hidden'; textTrang = 'Đang ẩn';
      } else if (Number(p.quantity || 0) === 0) {
        clsTrang = 'status-cancelled'; textTrang = 'Hết hàng';
      } else if (Number(p.quantity || 0) >= 1 && Number(p.quantity || 0) <= 5) {
        clsTrang = 'status-pending'; textTrang = 'Sắp hết';
      }
      pillTrang.className = 'badge-status ' + clsTrang;
      pillTrang.textContent = textTrang;
      const tDaBan = document.createElement('div');  // FR-025: số đã bán nằm dưới pill
      tDaBan.style.cssText = 'font-size:10px;color:var(--text-muted);margin-top:4px;';
      tDaBan.textContent = 'Đã bán: ' + (p.sold || 0);
      tdTrang.appendChild(pillTrang);
      tdTrang.appendChild(tDaBan);
      tr.appendChild(tdTrang);
      const tdCn = document.createElement('td');
      const btnSua = document.createElement('button');
      btnSua.className = 'admin-action-btn btn-edit';
      btnSua.textContent = '✏️ Sửa';
      btnSua.onclick = () => openEditSellerProduct(p.id);
      const btnAnHien = document.createElement('button');
      btnAnHien.className = 'admin-action-btn btn-edit';
      btnAnHien.textContent = p.is_active ? '🙈 Ẩn' : '👁️ Hiện';
      btnAnHien.onclick = () => sellerAnHien(p.id, p.is_active ? 0 : 1);
      [btnSua, btnAnHien].forEach((b) => tdCn.appendChild(b));
      tr.appendChild(tdCn);
      tbody.appendChild(tr);
    });
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}

async function openEditSellerProduct(productId) {
  try {
    const res = await fetch('/api/seller/san-pham');
    const result = await res.json();
    if (!result.status) { showToast('❌ ' + (result.message || 'Không tải được!')); return; }
    const p = (result.data || []).find((x) => x.id === productId);
    if (!p) { showToast('❌ Không có quyền thao tác trên sản phẩm này!'); return; }
    document.getElementById('adminProductModalTitle').textContent = '✏️ Chỉnh sửa sản phẩm';
    document.getElementById('editProductId').value = p.id;
    document.getElementById('editProductId').dataset.sellerMode = 'true';
    document.getElementById('prodName').value = p.name || '';
    document.getElementById('prodPrice').value = p.price || '';
    document.getElementById('prodOldPrice').value = p.old_price || '';
    document.getElementById('prodStock').value = p.quantity || 0;
    document.getElementById('prodEmoji').value = p.emoji || '';
    document.getElementById('prodDesc').value = p.description || '';
    khoaGiaTonKhoSellerMode(true); // Phase 4: Seller sua khong cham Gia/Ton kho
    await loadCategoriesForProductModal(p.category_name);
    document.getElementById('adminProductModal').classList.add('show');
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}

async function sellerAnHien(productId, isActive) {
  try {
    const res = await fetch(`/api/seller/san-pham/${productId}/an-hien`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ is_active: isActive })
    });
    const result = await res.json();
    showToast((result.status ? '✅ ' : '❌ ') + (result.message || ''));
    if (result.status) renderSellerProducts();
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}

// 015 FR-016/017: tab Quản lý nhập hàng — bảng + nút nhập theo từng dòng
 // Cache: giá nhập gần nhất theo từng sản phẩm (lấy từ log nhập hàng)
let giaNhapGanNhatMap = {};

async function taiGiaNhapGanNhat() {
  try {
    const res = await fetch('/api/seller/lich-su-nhap-hang');
    const result = await res.json();
    giaNhapGanNhatMap = {};
    if (result.status) {
      // Log đã sắp xếp mới nhất trước → giữ giá trị đầu tiên gặp cho mỗi sản phẩm
      result.data.forEach(r => {
        if (!(r.product_id in giaNhapGanNhatMap) && r.unit_cost != null) {
          giaNhapGanNhatMap[r.product_id] = r.unit_cost;
        }
      });
    }
  } catch (e) {
    giaNhapGanNhatMap = {};
  }
}

async function renderSellerNhapHang() {
  const tbody = document.getElementById('spNhapHangBody');
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;">Đang tải...</td></tr>';

  await taiGiaNhapGanNhat(); // nạp giá nhập gần nhất trước khi vẽ bảng

  try {
    const res = await fetch('/api/seller/san-pham');
    const result = await res.json();
    if (!result.status || !Array.isArray(result.data)) {
      tbody.innerHTML = `<tr><td colspan="5" style="text-align:center;">${escHtml(result.message || 'Không tải được sản phẩm!')}</td></tr>`;
      return;
    }

    const locTuKhoa = (document.getElementById('nhSearchFilter')?.value || '').trim().toLowerCase();
    const locTon = document.getElementById('nhFilterStock')?.value || 'all';
    let listLoc = result.data;
    if (locTuKhoa) listLoc = listLoc.filter(p => (p.name || '').toLowerCase().includes(locTuKhoa));
    if (locTon !== 'all') {
      listLoc = listLoc.filter(p => {
        const so = Number(p.quantity || 0);
        if (locTon === 'low-stock') return so >= 1 && so <= 5;
        if (locTon === 'out-of-stock') return so === 0;
        return so > 5;
      });
    }

    if (!listLoc.length) {
      tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;">Không tìm thấy kết quả</td></tr>';
      return;
    }

    tbody.innerHTML = listLoc.map(p => {
      const giaGoiY = giaNhapGanNhatMap[p.id] ?? '';
      let pillCls = 'user-status-active', pillText = 'Đang bán';
      if (!Number(p.is_active)) { pillCls = 'status-hidden'; pillText = 'Đang ẩn'; }
      else if (Number(p.quantity || 0) === 0) { pillCls = 'status-cancelled'; pillText = 'Hết hàng'; }
      else if (Number(p.quantity || 0) <= 5) { pillCls = 'status-pending'; pillText = 'Sắp hết'; }

      return `
        <tr>
          <td>
            <div style="font-weight:600;">${escHtml(p.emoji || '📦')} ${escHtml(p.name)}</div>
            <div style="font-size:11px; color:var(--text-muted);">${escHtml(p.category_name || '')}</div>
            <div style="font-size:11px; color:var(--text-muted);">Giá bán hiện tại: <b>${Number(p.price || 0).toLocaleString('vi-VN')}đ</b></div>
          </td>

          <td style="text-align:center; font-weight:700; font-size:15px;">
            ${Number(p.quantity || 0).toLocaleString('vi-VN')}
          </td>

          <td>
            <div style="display:flex; flex-direction:column; gap:6px;">
              <div style="display:flex; align-items:center; gap:6px;">
                <span style="font-size:16px; width:20px;">💰</span>
                <input type="number" id="nhGia${p.id}" min="0" placeholder="Giá nhập/đơn vị"
                  value="${giaGoiY}"
                  oninput="capNhatThanhTien(${p.id})"
                  style="flex:1; padding:6px 8px; border:1px solid var(--border); border-radius:6px; font-size:13px;">
              </div>
              <div style="display:flex; align-items:center; gap:6px;">
                <span style="font-size:16px; width:20px;">📦</span>
                <input type="number" id="nhQty${p.id}" min="1" step="1" value="10"
                  oninput="capNhatThanhTien(${p.id})"
                  style="flex:1; padding:6px 8px; border:1px solid var(--border); border-radius:6px; font-size:13px;">
              </div>
              <div id="nhTomTat${p.id}" style="font-size:11px; color:var(--text-muted); padding-left:26px; line-height:1.5;">
                ${tinhTomTatNhapHang(giaGoiY, 10, p.price || 0)}
              </div>
            </div>
          </td>

          <td style="text-align:center;">
            <span class="badge-status ${pillCls}">${pillText}</span>
            <div style="font-size:10px; color:var(--text-muted); margin-top:4px;">Đã bán: ${p.sold || 0}</div>
          </td>

          <td>
            <input type="text" id="nhNote${p.id}" placeholder="Ghi chú (VD: NCC ABC)"
              style="width:100%; padding:5px 8px; border:1px solid var(--border); border-radius:6px; font-size:12px; margin-bottom:6px;">
            <button class="admin-action-btn btn-confirm" style="width:100%;"
              onclick="nhapHangSeller(${p.id})">📥 Xác nhận nhập</button>
          </td>
        </tr>`;
    }).join('');

  } catch (e) {
    tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; color:var(--red);">❌ Lỗi kết nối</td></tr>';
  }
}

// Tính "Thành tiền", cập nhật live khi gõ
function tinhTomTatNhapHang(gia, sl) {
  const g = Number(gia) || 0;
  const s = Number(sl) || 0;
  if (g <= 0 || s <= 0) return 'Nhập giá & số lượng để xem thành tiền';

  const thanhTien = g * s;
  return `Thành tiền: <b>${thanhTien.toLocaleString('vi-VN')}đ</b>`;
}

function capNhatThanhTien(productId) {
  const giaInput = document.getElementById('nhGia' + productId);
  const slInput  = document.getElementById('nhQty' + productId);
  const tomTat   = document.getElementById('nhTomTat' + productId);
  if (!giaInput || !slInput || !tomTat) return;
  tomTat.innerHTML = tinhTomTatNhapHang(giaInput.value, slInput.value);
}

// Xác nhận nhập — bỏ prompt(), dùng ô ghi chú inline sẵn có
async function nhapHangSeller(productId) {
  const slRaw  = (document.getElementById('nhQty' + productId)?.value || '').trim();
  const giaRaw = (document.getElementById('nhGia' + productId)?.value || '').trim();
  const ghiChu = (document.getElementById('nhNote' + productId)?.value || '').trim();

  if (!/^\d+$/.test(slRaw) || Number(slRaw) <= 0) {
    showToast('⚠️ Số lượng nhập phải là số nguyên lớn hơn 0!');
    return;
  }
  if (giaRaw && Number(giaRaw) < 0) {
    showToast('⚠️ Giá nhập không được âm!');
    return;
  }

  try {
    const res = await fetch(`/api/seller/san-pham/${productId}/nhap-hang`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        so_luong: Number(slRaw),
        gia_nhap: giaRaw ? Number(giaRaw) : null,
        ghi_chu : ghiChu
      })
    });
    const result = await res.json();
    showToast((result.status ? '✅ ' : '❌ ') + (result.message || ''));
    if (result.status) {
      await renderSellerNhapHang();
      await renderLichSuNhapHang();
    }
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}
async function renderLichSuNhapHang() {
  const tbody = document.getElementById('tblLichSuNhapHangBody');
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;">Đang tải...</td></tr>';
  try {
    const res = await fetch('/api/seller/lich-su-nhap-hang');
    const result = await res.json();
    if (!result.status || !result.data.length) {
      tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:var(--text-muted);">Chưa có lịch sử nhập hàng</td></tr>';
      return;
    }
    tbody.innerHTML = result.data.map(r => `
      <tr>
        <td style="font-weight:700;color:var(--text-muted);">#${r.receipt_id}</td>
        <td>${escHtml(r.emoji || '')} ${escHtml(r.product_name)}</td>
        <td style="text-align:center;">${r.quantity}</td>
        <td>${r.unit_cost != null ? Number(r.unit_cost).toLocaleString('vi-VN') + 'đ' : '—'}</td>
        <td style="font-weight:700;color:var(--red);">${Number(r.total_cost).toLocaleString('vi-VN')}đ</td>
        <td style="font-size:12px;color:var(--text-muted);">${r.created_at || '—'}<br>${escHtml(r.note || '')}</td>
      </tr>
    `).join('');
  } catch (e) {
    tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:var(--red);">❌ Lỗi tải dữ liệu</td></tr>';
  }
}



// Ghi de luu/xoa seller dung endpoint co gate (004)
const _handleSaveProductGoc = handleSaveProduct;
handleSaveProduct = async function (e) {
  e.preventDefault();
  const isSellerMode = document.getElementById('editProductId').dataset.sellerMode === 'true';
  if (!isSellerMode) return _handleSaveProductGoc(e);
  const productId = document.getElementById('editProductId').value;
  const isEdit = !!productId;
  // Phase 4: Seller SUA chi gui field duoc phep (Ten/Danh muc/Emoji/Mo ta).
  // Gia ban o tab Gia, Ton kho o tab Nhap — khong gui kem de tranh tamper.
  // Them moi van gui price/quantity vi backend yeu cau dinh gia ban dau.
  const payload = {
    name: document.getElementById('prodName').value.trim(),
    emoji: document.getElementById('prodEmoji').value.trim(),
    description: document.getElementById('prodDesc').value.trim(),
    category_id: document.getElementById('prodCategory').value
  };
  if (!isEdit) {
    payload.price = document.getElementById('prodPrice').value;
    payload.old_price = document.getElementById('prodOldPrice').value || null;
    payload.quantity = document.getElementById('prodStock').value || 0;
  }
  if (!payload.name) { showToast('⚠️ Tên sản phẩm không được trống!'); return; }
  try {
    const url = isEdit
      ? `/api/seller/san-pham/${productId}`
      : '/api/seller/san-pham';
    const res = await fetch(url, {
      method: isEdit ? 'PUT' : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const result = await res.json();
    showToast((result.status ? '✅ ' : '❌ ') + (result.message || ''));
    if (result.status) {
      closeModal('adminProductModal');
      renderSellerProducts();
      loadProducts();
    }
  } catch (err) {
    showToast('❌ Lỗi kết nối!');
  }
};

// ============================================================
// PHASE 4 — PHIEU NHAP NHIEU DONG: autocomplete + xoa dong + doi ten =
// selection moi + tao SP moi neu chua ton tai + gop dong trung (backend)
// ============================================================
let _phieuNhapSeq = 0;

function themDongNhap() {
  const wrap = document.getElementById('phieuNhapRows');
  if (!wrap) return;
  _phieuNhapSeq += 1;
  const rowId = 'dongNhap-' + _phieuNhapSeq;
  const div = document.createElement('div');
  div.className = 'phieu-nhap-row';
  div.id = rowId;
  div.dataset.productId = '';
  div.style.cssText = 'padding:10px; border:1px solid var(--border);'
    + ' border-radius:8px; margin-bottom:8px; position:relative; background:var(--white);';
  div.innerHTML =
    '<div style="display:flex; gap:8px; flex-wrap:wrap; align-items:flex-end;">' +
    '<div style="flex:2; min-width:200px; position:relative;">' +
    '<label style="font-size:12px; color:var(--text-muted);">Sản phẩm (gõ để tìm)</label>' +
    '<input type="text" class="pn-ten" placeholder="Gõ tên sản phẩm..." autocomplete="off"' +
    ' style="width:100%; padding:8px 10px; border:1px solid var(--border); border-radius:8px;"' +
    ' oninput="goiYSanPham(\'' + rowId + '\')">' +
    '<div class="pn-goiy" style="display:none; position:absolute; z-index:50; left:0; right:0; top:100%;' +
    ' background:var(--white); border:1px solid var(--border); border-radius:8px;' +
    ' max-height:180px; overflow:auto; box-shadow:0 6px 18px rgba(0,0,0,0.12);"></div>' +
    '</div>' +
    '<div style="flex:0 0 110px;"><label style="font-size:12px; color:var(--text-muted);">Số lượng *</label>' +
    '<input type="text" inputmode="numeric" class="pn-qty" placeholder="VD: 10"' +
    ' style="width:100%; padding:8px 10px; border:1px solid var(--border); border-radius:8px;"></div>' +
    '<div style="flex:0 0 140px;"><label style="font-size:12px; color:var(--text-muted);">Giá nhập/đơn vị</label>' +
    '<input type="number" min="0" class="pn-cost" placeholder="VD: 50000"' +
    ' style="width:100%; padding:8px 10px; border:1px solid var(--border); border-radius:8px;"></div>' +
    '<div class="pn-ton" style="flex:0 0 130px; font-size:12px; color:var(--text-muted);">Tồn: —</div>' +
    '<div style="display:flex; gap:6px;">' +
    '<button type="button" class="admin-action-btn btn-edit pn-taomoi" style="display:none;"' +
    ' onclick="taoSanPhamVaNhap(\'' + rowId + '\')">✨ Tạo mới</button>' +
    '<button type="button" class="admin-action-btn btn-delete"' +
    ' onclick="xoaDongNhap(\'' + rowId + '\')">🗑 Xóa</button>' +
    '</div></div>';
  wrap.appendChild(div);
  div.querySelector('.pn-ten').focus();
}

function xoaDongNhap(rowId) {
  const row = document.getElementById(rowId);
  if (row) row.remove();
}

// Phase 4: doi ten sau khi da chon = selection moi → xoa product_id cu.
async function goiYSanPham(rowId) {
  const row = document.getElementById(rowId);
  if (!row) return;
  const inpTen = row.querySelector('.pn-ten');
  const hop = row.querySelector('.pn-goiy');
  row.dataset.productId = '';
  row.querySelector('.pn-ton').textContent = 'Tồn: —';
  capNhatNutTaoMoi(rowId);
  const kw = inpTen.value.trim();
  if (!kw) { hop.style.display = 'none'; hop.innerHTML = ''; return; }
  clearTimeout(row._goiYTimer);
  row._goiYTimer = setTimeout(async () => {
    try {
      const res = await fetch('/api/seller/san-pham/tim-kiem?q='
        + encodeURIComponent(kw) + '&limit=8');
      const rs = await res.json();
      const ds = (rs.status && rs.data) ? rs.data : [];
      if (!ds.length) {
        hop.innerHTML = '<div style="padding:8px 10px; font-size:13px; color:var(--text-muted);">'
          + 'Chưa có sản phẩm này — bấm “✨ Tạo mới” để tạo rồi nhập kho.</div>';
      } else {
        hop.innerHTML = '';
        ds.forEach((sp) => {
          const item = document.createElement('div');
          item.style.cssText = 'padding:8px 10px; font-size:13px; cursor:pointer;'
            + ' border-bottom:1px solid var(--border);';
          item.textContent = (sp.emoji ? sp.emoji + ' ' : '') + sp.name
            + ' (Tồn: ' + (sp.quantity || 0) + ')';
          item.onmouseenter = () => { item.style.background = 'var(--bg)'; };
          item.onmouseleave = () => { item.style.background = ''; };
          item.onclick = () => chonSanPhamNhap(rowId, sp);
          hop.appendChild(item);
        });
      }
      hop.style.display = 'block';
    } catch (e) { /* giu dropdown an khi mat mang */ }
  }, 250);
}

function chonSanPhamNhap(rowId, sp) {
  const row = document.getElementById(rowId);
  if (!row || !sp) return;
  row.dataset.productId = sp.id;
  row.querySelector('.pn-ten').value = sp.name;
  row.querySelector('.pn-ton').textContent = 'Tồn: ' + (sp.quantity || 0)
    + ' → mới: +' + '(nhập)';
  row.querySelector('.pn-goiy').style.display = 'none';
  capNhatNutTaoMoi(rowId);
}

function capNhatNutTaoMoi(rowId) {
  const row = document.getElementById(rowId);
  if (!row) return;
  const daChon = !!row.dataset.productId;
  const coTen = row.querySelector('.pn-ten').value.trim().length > 0;
  row.querySelector('.pn-taomoi').style.display = (!daChon && coTen) ? '' : 'none';
}

// Phase 4: tao SP moi tu phieu nhap (ten chua ton tai, chong trung backend).
async function taoSanPhamVaNhap(rowId) {
  const row = document.getElementById(rowId);
  if (!row) return;
  const ten = row.querySelector('.pn-ten').value.trim();
  const slText = row.querySelector('.pn-qty').value.trim();
  const giaNhap = row.querySelector('.pn-cost').value;
  if (!ten) { showToast('⚠️ Nhập tên sản phẩm mới!'); return; }
  if (!/^\d+$/.test(slText) || Number(slText) <= 0) {
    showToast('⚠️ Số lượng phải là số nguyên lớn hơn 0!');
    return;
  }
  try {
    const res = await fetch('/api/seller/san-pham/tao-va-nhap', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: ten, quantity: Number(slText), gia_nhap: giaNhap || 0 })
    });
    const rs = await res.json();
    showToast((rs.status ? '✅ ' : '❌ ') + (rs.message || ''));
    if (rs.status) {
      row.remove();
      themDongNhap();
      await renderSellerNhapHang();
      await renderLichSuNhapHang();
      if (typeof renderSellerProducts === 'function') renderSellerProducts();
    }
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}

// Phase 4: submit phieu nhieu dong — backend gop trung + tu tinh ton moi.
async function submitPhieuNhap() {
  const msg = document.getElementById('phieuNhapMsg');
  const rows = Array.from(document.querySelectorAll('.phieu-nhap-row'));
  const items = [];
  for (const row of rows) {
    const ten = row.querySelector('.pn-ten').value.trim();
    const slText = row.querySelector('.pn-qty').value.trim();
    if (!ten && !slText) continue; // bo qua dong trang
    if (!/^\d+$/.test(slText) || Number(slText) <= 0) {
      if (msg) msg.textContent = '⚠️ Dòng "' + (ten || '?') + '": số lượng phải là số nguyên lớn hơn 0!';
      showToast('⚠️ Số lượng phải là số nguyên lớn hơn 0!');
      return;
    }
    const dong = { quantity: Number(slText) };
    if (row.dataset.productId) dong.product_id = Number(row.dataset.productId);
    else if (ten) dong.product_name = ten;
    else {
      if (msg) msg.textContent = '⚠️ Mỗi dòng phải có sản phẩm (mã hoặc tên)!';
      return;
    }
    const cost = row.querySelector('.pn-cost').value;
    if (String(cost).trim() !== '') dong.unit_cost = Number(cost);
    items.push(dong);
  }
  if (!items.length) {
    if (msg) msg.textContent = '⚠️ Phiếu nhập phải có ít nhất một sản phẩm!';
    showToast('⚠️ Phiếu nhập phải có ít nhất một sản phẩm!');
    return;
  }
  try {
    if (msg) msg.textContent = '⏳ Đang nhập hàng...';
    const res = await fetch('/api/seller/nhap-hang', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        items,
        ghi_chu: document.getElementById('phieuNhapGhiChu').value.trim() || null
      })
    });
    const rs = await res.json();
    if (msg) msg.textContent = (rs.status ? '✅ ' : '❌ ') + (rs.message || '');
    showToast((rs.status ? '✅ ' : '❌ ') + (rs.message || ''));
    if (rs.status) {
      document.getElementById('phieuNhapRows').innerHTML = '';
      document.getElementById('phieuNhapGhiChu').value = '';
      themDongNhap();
      await renderSellerNhapHang();
      await renderLichSuNhapHang();
      if (typeof renderSellerProducts === 'function') renderSellerProducts();
      if (typeof renderGiaBan === 'function') renderGiaBan();
    }
  } catch (e) {
    if (msg) msg.textContent = '❌ Lỗi kết nối!';
    showToast('❌ Lỗi kết nối!');
  }
}

// ============================================================
// 015 FR-026/027/028 — DON HANG SELLER dung /api/seller/don-hang (co gate)
// ============================================================
renderSellerOrders = async function () {
  const tbody = document.getElementById('tblSellerOrdersBody');
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="8" style="text-align:center;">Đang tải...</td></tr>';
  try {
    const res = await fetch('/api/seller/don-hang');
    const result = await res.json();
    tbody.innerHTML = '';
    if (!result.status) {
      const tr = document.createElement('tr');
      const td = document.createElement('td');
      td.colSpan = 9;
      td.style.textAlign = 'center';
      td.textContent = result.message || 'Không tải được đơn hàng!';
      tr.appendChild(td);
      tbody.appendChild(tr);
      return;
    }
    if (!result.data.length) {
      const tr = document.createElement('tr');
      const td = document.createElement('td');
      td.colSpan = 9;
      td.style.textAlign = 'center';
      td.textContent = 'Chưa có đơn hàng nào cho gian hàng này';
      tr.appendChild(td);
      tbody.appendChild(tr);
      return;
    }
    // 013: bộ lọc — trang thai don, loc client truoc khi vẽ bảng
    const locStatus = document.getElementById('soFilterStatus')?.value || 'all';
    let listLoc = result.data;
    if (locStatus !== 'all') listLoc = listLoc.filter(o => o.Status === locStatus);
    if (!listLoc.length) {
      const tr = document.createElement('tr');
      const td = document.createElement('td');
      td.colSpan = 8;
      td.style.textAlign = 'center';
      td.textContent = 'Không tìm thấy kết quả';
      tr.appendChild(td);
      tbody.appendChild(tr);
      return;
    }
   const nhanTrangThai = {
  Pending: 'Chờ duyệt', Paid: 'Đã thanh toán', Confirmed: 'Đã xác nhận', Shipping: 'Đang giao',
  Completed: 'Hoàn thành', Cancelled: 'Đã hủy'
};
const nhanNut = { Paid: '💰 Đã nhận tiền', Confirmed: '✅ Xác nhận', Shipping: '🚚 Giao hàng' };
const clsTrangThai = {
  Pending: 'status-pending', Paid: 'status-confirmed', Confirmed: 'status-confirmed',
  Shipping: 'status-shipping', Completed: 'status-done', Cancelled: 'status-cancelled'
};
    listLoc.forEach((o) => {
      const tr = document.createElement('tr');
      const laBank = o.PaymentMethod === 'Bank';
      const nutTiepTheo = {
        Pending: laBank ? 'Paid' : 'Confirmed',
        Paid: 'Shipping', Confirmed: 'Shipping'
      };
      const tdId = document.createElement('td');
      tdId.style.fontWeight = '700';
      tdId.textContent = '#' + o.OrderId;
      tr.appendChild(tdId);
      const tdKh = document.createElement('td');
      const dTen = document.createElement('div');
      dTen.style.fontWeight = '600';
      dTen.textContent = o.ReceiverName || '';
      const dPhone = document.createElement('div');
      dPhone.style.fontSize = '11px';
      dPhone.textContent = '📞 ' + (o.ReceiverPhone || '');
      tdKh.appendChild(dTen);
      tdKh.appendChild(dPhone);
      tr.appendChild(tdKh);
      const tdSp = document.createElement('td');   // 015 FR-027: tóm tắt mặt hàng shop này
      const dsItem = (o.Items || []).slice(0, 3);
      dsItem.forEach((it) => {
        const dSp = document.createElement('div');
        dSp.style.fontSize = '12px';
        dSp.textContent = (it.Emoji || '') + ' ' + (it.ProductName || '') + ' x' + (it.Quantity || 0);
        tdSp.appendChild(dSp);
      });
      if ((o.Items || []).length > 3) {
        const dThem = document.createElement('div');
        dThem.style.cssText = 'font-size:11px;color:var(--text-muted);';
        dThem.textContent = '…+' + String((o.Items || []).length - 3) + ' sản phẩm nữa';
        tdSp.appendChild(dThem);
      }
      if (!(o.Items || []).length) tdSp.textContent = '—';
      tr.appendChild(tdSp);
      const tdTien = document.createElement('td');
      tdTien.style.fontWeight = '700';
      tdTien.textContent = Number(o.TotalAmount || 0).toLocaleString('vi-VN') + 'đ';
      tr.appendChild(tdTien);
            const tdPay = document.createElement('td');
      const pillPay = document.createElement('span');
      pillPay.className = 'badge-status ' + (laBank ? 'status-confirmed' : 'status-pending');
      pillPay.textContent = laBank ? '🏦 Chuyển khoản' : '💵 COD';
      tdPay.appendChild(pillPay);
      tr.appendChild(tdPay);
      const tdTt = document.createElement('td');   // pill trạng thái
      const pillTt = document.createElement('span');
      pillTt.className = 'badge-status ' + (clsTrangThai[o.Status] || 'status-pending');
      pillTt.textContent = nhanTrangThai[o.Status] || o.Status;
      tdTt.appendChild(pillTt);
      tr.appendChild(tdTt);
      const tdNgay = document.createElement('td');
      tdNgay.style.fontSize = '12px';
      tdNgay.textContent = o.CreatedAt || '—';
      tr.appendChild(tdNgay);
      const tdCt = document.createElement('td');   // 015 FR-026: Xem chi tiết đơn hàng
      const btnCt = document.createElement('button');
      btnCt.className = 'admin-action-btn btn-edit';
      btnCt.textContent = '🔍 Xem chi tiết đơn hàng';
      btnCt.onclick = () => showChiTietDonHang(o);
      tdCt.appendChild(btnCt);
      tr.appendChild(tdCt);
      const tdCn = document.createElement('td');
      const tiep = nutTiepTheo[o.Status];
      if (tiep) {
        const btn = document.createElement('button');
        btn.className = 'admin-action-btn btn-confirm';
        btn.textContent = nhanNut[tiep];
        btn.onclick = () => sellerCapNhatDon(o.OrderId, tiep);
        tdCn.appendChild(btn);
      }

      if (o.Status === 'Pending' || o.Status === 'Paid') { const btnHuy = document.createElement('button');
        btnHuy.className = 'admin-action-btn btn-cancel';
        btnHuy.textContent = '✖ Hủy';
        btnHuy.onclick = () => sellerCapNhatDon(o.OrderId, 'Cancelled');
        tdCn.appendChild(btnHuy);
      }
      if (!tdCn.childNodes.length) tdCn.textContent = '—';
      tr.appendChild(tdCn);
      tbody.appendChild(tr);
    });
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
};

sellerCapNhatDon = async function (orderId, newStatus) {
  const canhBao = newStatus === 'Cancelled' ? '\nNếu khách đã thanh toán chuyển khoản, bạn cần hoàn tiền lại cho khách.' : '';
  if (!confirm(`Cập nhật đơn #${orderId} sang ${newStatus}?` + canhBao)) return;
  try {
    const res = await fetch(`/api/seller/don-hang/${orderId}/trang-thai`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: newStatus })
    });
    const result = await res.json();
    showToast((result.status ? '✅ ' : '❌ ') + (result.message || ''));
    if (result.status) renderSellerOrders();
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
};

// 015 FR-026/028: modal chi tiết đơn hàng — nội dung dùng textContent (chống XSS)
function showChiTietDonHang(o) {
  const modal = document.getElementById('sellerOrderDetailModal');
  if (!modal) return;
  const content = document.getElementById('sellerOrderDetailContent');
  if (!content) return;
  content.innerHTML = '';
  const fmtTien = (n) => Number(n || 0).toLocaleString('vi-VN') + 'đ';
 const nhanTT = { Pending: 'Chờ duyệt', Paid: 'Đã thanh toán', Confirmed: 'Đã xác nhận', Shipping: 'Đang giao',
                 Completed: 'Hoàn thành', Cancelled: 'Đã hủy' };
  const hang = (nhan, giaTri) => {
    const dong = document.createElement('div');
    dong.style.cssText = 'display:flex;justify-content:space-between;gap:16px;'
      + 'padding:7px 0;border-bottom:1px solid var(--border);font-size:13px;';
    const lb = document.createElement('div');
    lb.textContent = nhan;
    lb.style.color = 'var(--text-muted)';
    const vl = document.createElement('div');
    vl.textContent = giaTri;
    vl.style.cssText = 'font-weight:600;text-align:right;';
    dong.appendChild(lb);
    dong.appendChild(vl);
    content.appendChild(dong);
  };
  hang('Mã đơn', '#' + String(o.OrderId || ''));
  hang('Ngày đặt', String(o.CreatedAt || '—'));
  hang('Trạng thái', nhanTT[o.Status] || String(o.Status || '—'));
  hang('Người nhận', String(o.ReceiverName || '—'));
  hang('SĐT', String(o.ReceiverPhone || '—'));
  hang('Địa chỉ giao', String(o.ShippingAddress || '—'));
hang('Thanh toán', o.PaymentMethod === 'Bank' ? 'Chuyển khoản ngân hàng' : 'COD');
  const tieuDeSp = document.createElement('div');
  tieuDeSp.textContent = 'Mặt hàng trong đơn (của shop bạn)';
  tieuDeSp.style.cssText = 'font-weight:700;font-size:13px;color:var(--text-muted);padding:8px 0;';
  content.appendChild(tieuDeSp);
  const dsSp = document.createElement('div');
  if ((o.Items || []).length) {
    (o.Items || []).forEach((it) => {
      const dSp = document.createElement('div');
      dSp.style.cssText = 'font-size:13px;padding:5px 0;border-bottom:1px solid var(--border);';
      dSp.textContent = (it.Emoji || '') + ' ' + (it.ProductName || '—') + ' x' + (it.Quantity || 0)
        + ' × ' + fmtTien(it.UnitPrice) + ' = ' + fmtTien(it.TotalPrice);
      dsSp.appendChild(dSp);
    });
  } else {
    dsSp.textContent = '—';
  }
  content.appendChild(dsSp);
  hang('Tạm tính', fmtTien(o.SubTotal));
  hang('Chiết khấu', fmtTien(o.DiscountAmount));
  hang('Phí giao hàng', fmtTien(o.ShippingFee));
  hang('Tổng cộng', fmtTien(o.TotalAmount));
  hang('Ghi chú', String(o.Note || '—'));
  modal.classList.add('show');
}

// ============================================================
// 015 FR-029/030/031/032 — TONG QUAN GIAN HANG (endpoint co gate)
// Dung .admin-card + .stats-grid/.stat-box/.stat-val + .empty-state.
// ============================================================
renderSellerOverview = async function () {
  const container = document.getElementById('sellerOverviewContent');
  if (!container) return;
  container.innerHTML = '';
  const dangTai = document.createElement('div');
  dangTai.style.textAlign = 'center';
  dangTai.textContent = 'Đang tải thống kê...';
  container.appendChild(dangTai);
  try {
    const [rSp, rTk] = await Promise.all([
      fetch('/api/seller/san-pham'),
      fetch('/api/seller/thong-ke/tong-quan')
    ]);
    const reSp = await rSp.json();
    const tk = await rTk.json();
    container.innerHTML = '';
    if (!reSp.status || !Array.isArray(reSp.data)) {
      const khong = document.createElement('div');
      khong.className = 'empty-state';
      const p = document.createElement('p');
      p.textContent = reSp.message || 'Chưa có dữ liệu';
      khong.appendChild(p);
      container.appendChild(khong);
      return;
    }
    const d = tk.data || {};
    const dsSanPham = reSp.data;
    const tongSanPham = reSp.data.length;      // tổng sản phẩm của shop (FR-030)
    // Điều kiện sắp hết hàng: quantity >= 1 && quantity <= 5 (chỉ còn 1–5 cái)
    const sapHet = dsSanPham.filter(p => Number(p.quantity || 0) >= 1 && Number(p.quantity || 0) <= 5);
    const hetHang = dsSanPham.filter(p => Number(p.quantity || 0) === 0);
    const tongDaBan = dsSanPham.reduce((t, p) => t + (Number(p.sold || 0)), 0);
    if (!tongSanPham) {
      const khong = document.createElement('div');
      khong.className = 'empty-state';
      const p = document.createElement('p');
      p.textContent = 'Chưa có sản phẩm nào. Hãy thêm sản phẩm đầu tiên!';
      khong.appendChild(p);
      container.appendChild(khong);
      return;
    }
    const shop = currentUser?.store || {};
    const cardThuong = (title, phu) => {
      const card = document.createElement('div');
      card.className = 'admin-card';
      const hd = document.createElement('div');
      hd.style.cssText = 'display:flex;justify-content:space-between;align-items:center;';
      const t = document.createElement('h3');
      t.textContent = title;
      hd.appendChild(t);
      if (phu) hd.appendChild(phu);
      card.appendChild(hd);
      return card;
    };
    const pillHoatDong = document.createElement('span');  // 015 FR-029: shop Đang hoạt động
    pillHoatDong.className = 'user-status-active';
    pillHoatDong.textContent = 'Đang hoạt động';
    const cardShop = cardThuong('🏪 ' + (shop.store_name || 'Gian hàng của tôi'), pillHoatDong);
    const moTa = document.createElement('p');
    moTa.style.cssText = 'font-size:13px;color:var(--text-muted);margin:6px 0 0;';
    moTa.textContent = (shop.description || '') || '—';
    cardShop.appendChild(moTa);
    container.appendChild(cardShop);
    const cardThongKe = document.createElement('div');
    cardThongKe.className = 'admin-card';
    const grid = document.createElement('div');
    grid.className = 'stats-grid';
    const motBox = (nhan, giaTri, phu) => {
      const box = document.createElement('div');
      box.className = 'stat-box';
      const lb = document.createElement('div');
      lb.textContent = nhan;
      const val = document.createElement('div');
      val.className = 'stat-val';
      val.textContent = giaTri;
      box.appendChild(lb);
      box.appendChild(val);
      if (phu) {
        const ph = document.createElement('div');
        ph.style.cssText = 'font-size:11px;color:var(--text-muted);';
        ph.textContent = phu;
        box.appendChild(ph);
      }
      grid.appendChild(box);
    };
    motBox('Tổng sản phẩm', String(tongSanPham), 'đang bày bán');
    motBox('Sắp hết hàng', String(sapHet.length), 'còn 1–5 cái');
    motBox('Hết hàng', String(hetHang.length), 'cần nhập thêm');
    motBox('Tổng đã bán', String(tongDaBan), 'sản phẩm');
    cardThongKe.appendChild(grid);
    container.appendChild(cardThongKe);
    const cardDoanhThu = document.createElement('div');
    cardDoanhThu.className = 'admin-card';
    const hDoanhThu = document.createElement('h3');
    hDoanhThu.textContent = '💰 Doanh thu ước tính';
    cardDoanhThu.appendChild(hDoanhThu);
    const dThu = document.createElement('div');
    dThu.className = 'stat-val';
    dThu.textContent = 'Đã bán: ' + Number(d.doanh_thu || 0).toLocaleString('vi-VN') + 'đ';
    cardDoanhThu.appendChild(dThu);
    const dDon = document.createElement('p');
    dDon.style.cssText = 'font-size:13px;color:var(--text-muted);margin:4px 0 0;';
    dDon.textContent = String(d.tong_don || 0) + ' đơn · ' + String(d.cho_duyet || 0)
      + ' chờ duyệt · ' + String(d.dang_giao || 0) + ' đang giao · '
      + String(d.hoan_thanh || 0) + ' hoàn thành · ' + String(d.da_huy || 0) + ' đã hủy';
    cardDoanhThu.appendChild(dDon);
    container.appendChild(cardDoanhThu);
        const cardNam = taoCardDoanhThuNam();
    container.appendChild(cardNam);
    await renderDoanhThuSellerTheoNam(new Date().getFullYear());
        const cardTopSp = document.createElement('div');
    cardTopSp.className = 'admin-card';
    if ((d.top_san_pham || []).length) {
      const hTop = document.createElement('h3');
      hTop.textContent = '🔥 Top sản phẩm bán chạy';
      cardTopSp.appendChild(hTop);
      (d.top_san_pham || []).forEach((tp) => {
        const dong = document.createElement('div');
        dong.style.cssText = 'display:flex;justify-content:space-between;padding:6px 0;'
          + 'border-bottom:1px solid var(--border);font-size:13px;';
        const ten = document.createElement('div');
        ten.textContent = String(tp.ProductName || tp.ten || '—');
        const sl = document.createElement('div');
        sl.textContent = 'Đã bán: ' + String(tp.TotalQuantity || tp.sold || 0);
        sl.style.cssText = 'font-weight:600;color:var(--text-muted);';
        dong.appendChild(ten);
        dong.appendChild(sl);
        cardTopSp.appendChild(dong);
      });
    }
    // container.appendChild(cardTopSp);
  } catch (e) {
    const loi = document.createElement('div');
    loi.className = 'empty-state';
    const p = document.createElement('p');
    p.textContent = '❌ Lỗi tải dữ liệu!';
    loi.appendChild(p);
    container.appendChild(loi);
  }
};
// 010 US2 — TRANG SHOP (tách khỏi Tổng quan): đọc shop về điền vào form spane-shop
async function renderTrangShop() {
  const inputTen = document.getElementById('sellerShopName');
  if (!inputTen) return;
  try {
    const res    = await fetch('/api/seller/trang-shop');
    const result = await res.json();
    if (!result.status) {
      showToast('❌ ' + (result.message || 'Không tải được thông tin shop!'));
      return;
    }
    document.getElementById('sellerShopName').value = result.data.store_name || '';
    document.getElementById('sellerShopDesc').value = result.data.description || '';
    const tn = result.data.tham_nien;
    document.getElementById('sellerShopThamNien').value =
      (tn === null || tn === undefined) ? '' : tn;
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}

async function sellerLuuTrangShop() {
  const payload = {
    ten_shop: document.getElementById('sellerShopName').value,
    gioi_thieu: document.getElementById('sellerShopDesc').value,
    tham_nien: document.getElementById('sellerShopThamNien').value === ''
      ? null
      : Number(document.getElementById('sellerShopThamNien').value)
  };
  try {
    const res = await fetch('/api/seller/trang-shop', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const result = await res.json();
    showToast((result.status ? '✅ ' : '❌ ') + (result.message || ''));
    if (result.status) renderTrangShop();
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}

// ============================================================
// 010 US3 — QUẢN LÝ GIÁ BÁN (tách khỏi Sản phẩm): bảng giá spane-gia
// ============================================================
async function renderGiaBan() {
  const tbody = document.getElementById('tblSellerGiaBody');
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;">Đang tải...</td></tr>';
  try {
    const res    = await fetch('/api/seller/san-pham');
    const result = await res.json();
    tbody.innerHTML = '';
    if (!result.status) {
      const tr = document.createElement('tr');
      const td = document.createElement('td');
      td.colSpan = 5;
      td.style.textAlign = 'center';
      td.textContent = result.message || 'Không tải được sản phẩm!';
      tr.appendChild(td);
      tbody.appendChild(tr);
      return;
    }
    if (!result.data.length) {
      const tr = document.createElement('tr');
      const td = document.createElement('td');
      td.colSpan = 5;
      td.style.textAlign = 'center';
      td.textContent = 'Chưa có sản phẩm nào. Hãy thêm sản phẩm trước!';
      tr.appendChild(td);
      tbody.appendChild(tr);
      return;
    }
    // Phase 4: mo hinh gia goc + gia KM + checkbox giam gia.
    // Tat checkbox = ban dung gia goc (khong active KM).
    result.data.forEach((p) => {
      const dangGiam = p.old_price != null && Number(p.old_price) > Number(p.price || 0);
      const giaGocHT = dangGiam ? Number(p.old_price) : Number(p.price || 0);
      const tr = document.createElement('tr');
      const tdTen = document.createElement('td');
      const bTen = document.createElement('div');
      bTen.style.fontWeight = '600';
      bTen.textContent = (p.emoji ? p.emoji + ' ' : '') + (p.name || '');
      const dCat = document.createElement('div');
      dCat.style.cssText = 'font-size:11px;color:var(--text-muted);';
      let moTaGia = 'Bán: ' + Number(p.price || 0).toLocaleString('vi-VN') + 'đ';
      if (dangGiam) {
        const pct = Math.round((1 - Number(p.price) / Number(p.old_price)) * 100);
        moTaGia = 'KM: ' + Number(p.price).toLocaleString('vi-VN') + 'đ'
          + ' (gốc ' + Number(p.old_price).toLocaleString('vi-VN') + 'đ, -' + pct + '%)';
      }
      dCat.textContent = (p.category_name || '') + ' • ' + moTaGia
        + ' • Tồn: ' + (p.quantity || 0);
      tdTen.appendChild(bTen);
      tdTen.appendChild(dCat);
      tr.appendChild(tdTen);
      const tdGoc = document.createElement('td');
      const inpGoc = document.createElement('input');
      inpGoc.type = 'number';
      inpGoc.min = '1';
      inpGoc.id = 'giaGoc-' + p.id;
      inpGoc.value = giaGocHT || '';
      inpGoc.style.cssText = 'width:130px; padding:6px 8px; border:1px solid var(--border); border-radius:6px;';
      tdGoc.appendChild(inpGoc);
      tr.appendChild(tdGoc);
      const tdKM = document.createElement('td');
      const inpKM = document.createElement('input');
      inpKM.type = 'number';
      inpKM.min = '0';
      inpKM.id = 'giaKM-' + p.id;
      inpKM.value = dangGiam ? p.price : '';
      inpKM.disabled = !dangGiam;
      inpKM.placeholder = 'Nhập giá KM...';
      inpKM.style.cssText = 'width:130px; padding:6px 8px; border:1px solid var(--border); border-radius:6px;';
      tdKM.appendChild(inpKM);
      tr.appendChild(tdKM);
      const tdChk = document.createElement('td');
      tdChk.style.textAlign = 'center';
      const chk = document.createElement('input');
      chk.type = 'checkbox';
      chk.id = 'chkGiam-' + p.id;
      chk.checked = dangGiam;
      chk.title = 'Tick để kích hoạt giảm giá';
      chk.onchange = () => toggleGiaKM(p.id);
      tdChk.appendChild(chk);
      tr.appendChild(tdChk);
      const tdCn = document.createElement('td');
      const btn = document.createElement('button');
      btn.className = 'admin-action-btn btn-edit';
      btn.textContent = '💾 Lưu giá';
      btn.onclick = () => sellerDoiGia(p.id);
      tdCn.appendChild(btn);
      tr.appendChild(tdCn);
      tbody.appendChild(tr);
    });
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}

// Phase 4: bat/tat o Gia KM theo checkbox Giam gia.
function toggleGiaKM(productId) {
  const km = document.getElementById('giaKM-' + productId);
  const chk = document.getElementById('chkGiam-' + productId);
  if (!km || !chk) return;
  km.disabled = !chk.checked;
  if (!chk.checked) km.value = '';
}

async function sellerDoiGia(productId) {
  const elGoc = document.getElementById('giaGoc-' + productId);
  const elKM = document.getElementById('giaKM-' + productId);
  const elChk = document.getElementById('chkGiam-' + productId);
  if (!elGoc || !elKM || !elChk) return;
  const giam = elChk.checked;
  const goc = Number(elGoc.value);
  // Validation UX (backend van la validator cuoi — khong tin client).
  if (!Number.isFinite(goc) || goc <= 0) {
    showToast('⚠️ Giá gốc phải lớn hơn 0!');
    return;
  }
  let payload;
  if (giam) {
    const kmText = String(elKM.value).trim();
    if (kmText === '') { showToast('⚠️ Đã bật giảm giá thì phải nhập giá khuyến mãi!'); return; }
    const km = Number(kmText);
    if (!Number.isFinite(km) || km < 0) {
      showToast('⚠️ Giá khuyến mãi phải lớn hơn hoặc bằng 0!');
      return;
    }
    if (!(km < goc)) {
      showToast('⚠️ Giá khuyến mãi phải nhỏ hơn giá gốc!');
      return;
    }
    payload = { gia_goc: goc, gia_khuyen_mai: km, giam_gia: true };
  } else {
    // Tat giam gia → ban dung gia goc, khong active KM.
    payload = { gia_goc: goc, giam_gia: false };
  }
  try {
    const res = await fetch('/api/seller/san-pham/' + productId + '/gia', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const result = await res.json();
    let thongBao = (result.status ? '✅ ' : '❌ ') + (result.message || '');
    if (result.status && result.data && result.data.discount_percent != null) {
      thongBao += ' (-' + result.data.discount_percent + '%)';
    }
    showToast(thongBao);
    if (result.status) renderGiaBan();
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}
function resetUserHome(e) {
  if (e && e.preventDefault) e.preventDefault();
  clearUserFilters();
  loadProducts();
  window.scrollTo({ top: 0, behavior: 'smooth' });
}
function openAddQuanLyModal() {
  ['qlTen','qlUsername','qlPass','qlPhone','qlAddress']
    .forEach(id => { document.getElementById(id).value = ''; });
  document.getElementById('addQuanLyModal').classList.add('show');
}

async function handleThemQuanLy() {
  const ten_user    = document.getElementById('qlTen').value.trim();
  const tendangnhap = document.getElementById('qlUsername').value.trim();
  const mat_khau    = document.getElementById('qlPass').value;
  const sdt         = document.getElementById('qlPhone').value.trim();
  const dia_chi     = document.getElementById('qlAddress').value.trim();

  if (!ten_user || !tendangnhap || !mat_khau) {
    showToast('⚠️ Vui lòng điền đầy đủ Tên, Tên đăng nhập và Mật khẩu!'); return;
  }
  if (mat_khau.length < 6) {
    showToast('⚠️ Mật khẩu phải có ít nhất 6 ký tự!'); return;
  }
  try {
    const res = await fetch('/api/quan-ly', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ten_user, tendangnhap, mat_khau, sdt, dia_chi })
    });
    const result = await res.json();
    showToast((result.status ? '✅ ' : '❌ ') + result.message);
    if (result.status) {
      closeModal('addQuanLyModal');
      renderAdminUsers();
    }
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}
// ============================================================
// SELLER — DOANH THU THEO NĂM (gọi /api/seller/thong-ke/doanh-thu-theo-thang)
// ============================================================
function taoCardDoanhThuNam() {
  const card = document.createElement('div');
  card.className = 'admin-card';

  const namHienTai = new Date().getFullYear();
  let opts = '';
  for (let y = namHienTai; y >= namHienTai - 5; y--) {
    opts += `<option value="${y}">${y}</option>`;
  }

  card.innerHTML = `
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
      <h3 style="margin:0;">📊 Doanh thu theo năm</h3>
      <div style="display:flex; align-items:center; gap:8px;">
        <label for="sellerRevYear" style="font-size:13px;">Năm</label>
        <select id="sellerRevYear"
          style="padding:6px 10px; border:1px solid var(--border); border-radius:6px; font-family:inherit;">
          ${opts}
        </select>
      </div>
    </div>
    <div id="sellerRevSummary" style="margin:12px 0; font-size:14px;"></div>
    <div id="sellerRevChart"
         style="display:flex; align-items:flex-end; gap:8px; height:180px; padding-bottom:24px; position:relative;"></div>
  `;

  card.querySelector('#sellerRevYear')
      .addEventListener('change', e => renderDoanhThuSellerTheoNam(e.target.value));
  return card;
}

async function renderDoanhThuSellerTheoNam(year) {
  const chart   = document.getElementById('sellerRevChart');
  const summary = document.getElementById('sellerRevSummary');
  if (!chart || !summary) return;

  const fmt = n => Number(n || 0).toLocaleString('vi-VN') + 'đ';
  summary.textContent = '⏳ Đang tải...';
  chart.innerHTML = '';

  try {
    const res    = await fetch('/api/seller/thong-ke/doanh-thu-theo-thang?year=' + encodeURIComponent(year));
    const result = await res.json();

    if (!result.status) {
      summary.textContent = '❌ ' + (result.message || 'Không tải được doanh thu!');
      return;
    }

    // Chuẩn hoá về đúng 12 tháng (tháng thiếu = 0)
    const thang = Array.from({ length: 12 }, () => ({ doanh_thu: 0, so_don: 0 }));
    (result.data || []).forEach((d, i) => {
      const idx = (Number(d.thang ?? d.month) || (i + 1)) - 1;
      if (idx >= 0 && idx < 12) {
        thang[idx] = { doanh_thu: Number(d.doanh_thu) || 0, so_don: Number(d.so_don) || 0 };
      }
    });

    const tongNam  = thang.reduce((s, m) => s + m.doanh_thu, 0);
    const tongDon  = thang.reduce((s, m) => s + m.so_don, 0);
    const maxRev   = Math.max(...thang.map(m => m.doanh_thu), 1);

    summary.innerHTML =
      `Tổng doanh thu năm <b>${escHtml(String(year))}</b>: ` +
      `<b style="color:var(--red); font-size:16px;">${fmt(tongNam)}</b>` +
      ` <span style="color:var(--text-muted);">(${tongDon} đơn)</span>`;

    if (tongNam === 0) {
      chart.innerHTML = `<div style="width:100%; text-align:center; align-self:center; color:var(--text-muted);">
        Chưa có doanh thu trong năm ${escHtml(String(year))}</div>`;
      return;
    }

    chart.innerHTML = thang.map((m, i) => {
      const pct = Math.round(m.doanh_thu / maxRev * 100);
      const co  = m.doanh_thu > 0;
      return `
        <div style="flex:1; display:flex; flex-direction:column; align-items:center;
                    gap:4px; height:100%; justify-content:flex-end;">
          ${co ? `<div style="font-size:9px; color:var(--text-muted); font-weight:600;">
                    ${(m.doanh_thu / 1e6).toFixed(m.doanh_thu >= 1e7 ? 0 : 1)}tr</div>` : ''}
          <div style="width:100%; background:${co ? 'var(--primary)' : 'var(--border)'};
                      border-radius:4px 4px 0 0; height:${Math.max(pct, 3)}%;"
               title="Tháng ${i + 1}: ${fmt(m.doanh_thu)} (${m.so_don} đơn)"></div>
          <div style="font-size:10px; color:var(--text-muted); font-weight:600;
                      position:absolute; bottom:0;">T${i + 1}</div>
        </div>`;
    }).join('');

  } catch (e) {
    summary.textContent = '❌ Lỗi kết nối!';
    console.error('Lỗi renderDoanhThuSellerTheoNam:', e);
  }
}
async function xacNhanDaNhanHang(orderId) {
  if (!confirm(`Xác nhận bạn đã nhận được đơn #${orderId}?`)) return;
  try {
    const res    = await fetch(`/api/don-hang/${orderId}/xac-nhan-da-nhan`, { method: 'PUT' });
    const result = await res.json();
    showToast((result.status ? '✅ ' : '❌ ') + (result.message || ''));
    await loadUserOrders();
    await taiThongBao();
  } catch (e) {
    showToast('❌ Lỗi kết nối!');
  }
}

// ============================================================
// VOUCHER SELLER — chuyển ra phạm vi toàn cục (trước đây nằm trong openProfileModal)
// ============================================================
let sellerVoucherEditingId = null;
let sellerVoucherProducts = [];
function formatVoucherMoney(v) {
  return Number(v || 0).toLocaleString('vi-VN') + 'đ';
}

function showSellerVoucherMessage(message, ok=false) {
  const el = document.getElementById('sellerVoucherMessage');
  if (!el) return;
  el.style.display = 'block';
  el.style.color = ok ? 'var(--green, #16803c)' : 'var(--red, #c0392b)';
  el.textContent = message || '';
}

function clearSellerVoucherMessage() {
  const el = document.getElementById('sellerVoucherMessage');
  if (el) { el.style.display = 'none'; el.textContent = ''; }
}

function showSellerVoucherModalMessage(message, ok=false) {
  const el = document.getElementById('sellerVoucherModalMessage');
  if (!el) return;
  el.style.display = 'block';
  el.style.color = ok ? 'var(--green, #16803c)' : 'var(--red, #c0392b)';
  el.textContent = message || '';
}

function clearSellerVoucherModalMessage() {
  const el = document.getElementById('sellerVoucherModalMessage');
  if (el) { el.style.display = 'none'; el.textContent = ''; }
}

function taoMaVoucherNgauNhien() {
  return 'SALE' + Math.random().toString(36).slice(2, 6).toUpperCase();
}

function giaTriDatetimeLocal(date) {
  const pad = n => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth()+1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function toggleSellerVoucherAllProducts() {
  const all = document.getElementById('sellerVoucherAllProducts')?.checked !== false;
  const wrap = document.getElementById('sellerVoucherProductsWrap');
  if (wrap) wrap.style.display = all ? 'none' : 'block';
}

async function openSellerVoucherModal() {
  resetSellerVoucherForm();
  document.getElementById('sellerVoucherModal')?.classList.add('show');
  await loadSellerVoucherProducts();
}

function validateSellerVoucherForm() {
  const code = (document.getElementById('sellerVoucherCode')?.value || '').trim();
  const name = (document.getElementById('sellerVoucherName')?.value || '').trim();
  const type = document.getElementById('sellerVoucherType')?.value;
  const value = Number(document.getElementById('sellerVoucherValue')?.value);
  const min = Number(document.getElementById('sellerVoucherMin')?.value);
  const max = Number(document.getElementById('sellerVoucherMax')?.value || 0);
  const qty = Number(document.getElementById('sellerVoucherQty')?.value);
  const start = document.getElementById('sellerVoucherStart')?.value;
  const end = document.getElementById('sellerVoucherEnd')?.value;
  const allProducts = document.getElementById('sellerVoucherAllProducts')?.checked !== false;
  const selected = [...document.querySelectorAll('#sellerVoucherProducts input[type="checkbox"]:checked')].map(e => Number(e.value));

  if (!code) return 'Mã Voucher không được để trống.';
  if (!name) return 'Tên Voucher không được để trống.';
  if (!['PERCENT','FIXED'].includes(type)) return 'Loại giảm giá không hợp lệ.';
  if (!Number.isFinite(value) || value <= 0 || (type === 'PERCENT' && value > 100)) {
    return type === 'PERCENT' ? 'PERCENT phải lớn hơn 0 và không quá 100%.' : 'FIXED phải lớn hơn 0.';
  }
  if (!Number.isFinite(min) || min < 0) return 'MinOrderValue phải >= 0.';
  if (!Number.isFinite(max) || max < 0) return 'MaxDiscount phải >= 0.';
  if (!Number.isInteger(qty) || qty < 0) return 'Quantity phải là số nguyên >= 0.';
  if (!start || !end) return 'Vui lòng nhập đầy đủ thời gian hiệu lực.';
  if (new Date(start) > new Date(end)) return 'StartAt phải nhỏ hơn hoặc bằng EndAt.';
  if (allProducts) {
    if (!sellerVoucherProducts.length) return 'Gian hàng chưa có sản phẩm để áp dụng Voucher.';
  } else if (!selected.length) {
    return 'Vui lòng chọn ít nhất một sản phẩm áp dụng Voucher.';
  }
  return null;
}

async function loadSellerVoucherProducts(selectedIds=[]) {
  const box = document.getElementById('sellerVoucherProducts');
  if (!box) return;
  box.innerHTML = '<span style="color:var(--text-muted);font-size:13px;">⏳ Đang tải sản phẩm...</span>';
  try {
    const r = await fetch('/api/seller/san-pham');
    const j = await r.json();
    if (!j.status) throw new Error(j.message || 'Không thể tải sản phẩm.');
    sellerVoucherProducts = j.data || [];
    if (!sellerVoucherProducts.length) {
      box.innerHTML = '<span style="color:var(--text-muted);font-size:13px;">Chưa có sản phẩm trong gian hàng.</span>';
      return;
    }
    const selected = new Set((selectedIds || []).map(Number));
    box.innerHTML = sellerVoucherProducts.map(p => {
      const id = Number(p.id ?? p.ProductId);
      const name = p.name ?? p.ProductName ?? ('Sản phẩm #' + id);
      const price = p.price ?? p.Price ?? 0;
      return `<label style="display:flex;gap:8px;align-items:center;padding:9px;border:1px solid var(--border);border-radius:8px;">
        <input type="checkbox" value="${id}" ${selected.has(id) ? 'checked' : ''}>
        <span><b>${escHtml(name)}</b><br><small>${formatVoucherMoney(price)}</small></span>
      </label>`;
    }).join('');
  } catch (e) {
    box.innerHTML = '<span style="color:var(--red,#c0392b);font-size:13px;">Không thể tải danh sách sản phẩm.</span>';
  }
}

async function renderSellerVouchers() {
  const body = document.getElementById('tblSellerVouchersBody');
  if (!body) return;
  body.innerHTML = '<tr><td colspan="11" style="text-align:center;padding:20px;">⏳ Đang tải Voucher...</td></tr>';
  await loadSellerVoucherProducts();
  try {
    const r = await fetch('/api/voucher');
    const j = await r.json();
    if (!j.status) {
      body.innerHTML = `<tr><td colspan="11" style="text-align:center;color:var(--red,#c0392b);">${escHtml(j.message || 'Không thể tải Voucher.')}</td></tr>`;
      return;
    }
    const rows = j.data || [];
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="11" style="text-align:center;padding:24px;color:var(--text-muted);">Chưa có Voucher. Tạo Voucher đầu tiên để áp dụng cho sản phẩm của bạn.</td></tr>';
      return;
    }
    body.innerHTML = rows.map(v => `<tr>
      <td><b>${escHtml(v.Code || '')}</b></td>
      <td>${escHtml(v.DiscountType)}</td>
      <td>${Number(v.DiscountValue).toLocaleString('vi-VN')}${v.DiscountType === 'PERCENT' ? '%' : 'đ'}</td>
      <td>${formatVoucherMoney(v.MinOrderValue)}</td>
      <td>${formatVoucherMoney(v.MaxDiscount)}</td>
      <td>${v.StartDate || '—'}</td>
      <td>${v.EndDate || '—'}</td>
      <td>${v.Quantity}</td>
      <td>${v.UsedQuantity}</td>
      <td>${v.IsActive ? 'Đang bật' : 'Đã tắt'}</td>
      <td style="white-space:nowrap;">
        <button class="admin-action-btn btn-edit" onclick="suaSellerVoucher(${v.VoucherId})">Sửa</button>
        <button class="admin-action-btn" onclick="toggleSellerVoucher(${v.VoucherId})">${v.IsActive ? 'Tắt' : 'Bật'}</button>
        <button class="admin-action-btn btn-delete" onclick="xoaSellerVoucher(${v.VoucherId})">Xóa</button>
      </td>
    </tr>`).join('');
  } catch (e) {
    body.innerHTML = '<tr><td colspan="11" style="text-align:center;color:var(--red,#c0392b);">Không thể tải danh sách Voucher.</td></tr>';
  }
}

function resetSellerVoucherForm() {
  sellerVoucherEditingId = null;
  clearSellerVoucherMessage();
  clearSellerVoucherModalMessage();
  const now = new Date();
  const end = new Date(now.getTime() + 7 * 24 * 60 * 60 * 1000);
  const code = taoMaVoucherNgauNhien();
  const set = (id, value) => { const e = document.getElementById(id); if (e) e.value = value; };
  set('sellerVoucherCode', code);
  set('sellerVoucherName', 'Ưu đãi ' + code);
  set('sellerVoucherValue', '10');
  set('sellerVoucherMin', '0');
  set('sellerVoucherMax', '0');
  set('sellerVoucherStart', giaTriDatetimeLocal(now));
  set('sellerVoucherEnd', giaTriDatetimeLocal(end));
  set('sellerVoucherQty', '100');
  set('sellerVoucherType', 'PERCENT');
  set('sellerVoucherActive', '1');
  const all = document.getElementById('sellerVoucherAllProducts');
  if (all) all.checked = true;
  toggleSellerVoucherAllProducts();
  updateSellerVoucherTypeHint();
  const btn = document.getElementById('btnSaveSellerVoucher');
  if (btn) btn.textContent = 'Lưu Voucher';
  const title = document.getElementById('sellerVoucherModalTitle');
  if (title) title.textContent = '🎟️ Tạo Voucher';
}

function updateSellerVoucherTypeHint() {
  const type = document.getElementById('sellerVoucherType')?.value || 'PERCENT';
  const hint = document.getElementById('sellerVoucherValueHint');
  const input = document.getElementById('sellerVoucherValue');
  if (input) input.max = type === 'PERCENT' ? '100' : '';
  if (hint) {
    hint.textContent = type === 'PERCENT'
      ? 'Giảm theo % giá trị đơn hàng (1–100).'
      : 'Giảm số tiền cố định cho mỗi đơn.';
  }
}

function buildSellerVoucherPayload() {
  const allProducts = document.getElementById('sellerVoucherAllProducts')?.checked !== false;
  const productIds = allProducts
    ? sellerVoucherProducts.map(p => Number(p.id ?? p.ProductId))
    : [...document.querySelectorAll('#sellerVoucherProducts input[type="checkbox"]:checked')].map(e => Number(e.value));
  const code = (document.getElementById('sellerVoucherCode')?.value || '').trim() || taoMaVoucherNgauNhien();
  const name = (document.getElementById('sellerVoucherName')?.value || '').trim() || ('Ưu đãi ' + code);
  return {
    Code: code.toUpperCase(),
    Name: name,
    DiscountType: document.getElementById('sellerVoucherType').value,
    DiscountValue: document.getElementById('sellerVoucherValue').value,
    MinOrderValue: document.getElementById('sellerVoucherMin').value || 0,
    MaxDiscount: document.getElementById('sellerVoucherMax').value || 0,
    StartDate: document.getElementById('sellerVoucherStart').value,
    EndDate: document.getElementById('sellerVoucherEnd').value,
    Quantity: document.getElementById('sellerVoucherQty').value,
    ProductIds: productIds
  };
}

async function saveSellerVoucher() {
  clearSellerVoucherMessage();
  clearSellerVoucherModalMessage();
  if (!sellerVoucherProducts.length) await loadSellerVoucherProducts();
  const error = validateSellerVoucherForm();
  if (error) { showSellerVoucherModalMessage(error); return; }
  const payload = buildSellerVoucherPayload();
  const desiredActive = document.getElementById('sellerVoucherActive')?.value === '1';
  const id = sellerVoucherEditingId;
  const btn = document.getElementById('btnSaveSellerVoucher');
  if (btn) { btn.disabled = true; btn.textContent = '⏳ Đang lưu...'; }
  try {
    const r = await fetch(id ? '/api/voucher/' + id : '/api/voucher', {
      method: id ? 'PUT' : 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify(payload)
    });
    const j = await r.json();
    if (!j.status) { showSellerVoucherModalMessage(j.message || 'Không thể lưu Voucher.'); return; }
    let savedId = id || j.data?.VoucherId;
    if (!savedId && !desiredActive) {
      const lr = await fetch('/api/voucher');
      const lj = await lr.json();
      const saved = (lj.data || []).find(v => String(v.Code || '').toUpperCase() === payload.Code.toUpperCase());
      savedId = saved?.VoucherId;
    }
    if (savedId && desiredActive === false) {
      const tr = await fetch('/api/voucher/' + savedId + '/toggle', {method:'POST'});
      const tj = await tr.json();
      if (!tj.status) { showSellerVoucherModalMessage(tj.message || 'Voucher đã lưu nhưng không thể tắt.'); return; }
    }
    closeModal('sellerVoucherModal');
    resetSellerVoucherForm();
    showSellerVoucherMessage(j.message || 'Đã lưu Voucher.', true);
    await renderSellerVouchers();
  } catch (e) {
    showSellerVoucherModalMessage('Không thể kết nối tới máy chủ.');
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = 'Lưu Voucher'; }
  }
}

async function suaSellerVoucher(id) {
  try {
    const r = await fetch('/api/voucher/' + id);
    const j = await r.json();
    if (!j.status) { showSellerVoucherMessage(j.message || 'Không thể tải Voucher.'); return; }
    const v = j.data;
    await loadSellerVoucherProducts(v.ProductIds || []);
    sellerVoucherEditingId = v.VoucherId;
    document.getElementById('sellerVoucherCode').value = v.Code || '';
    document.getElementById('sellerVoucherName').value = v.Name || '';
    document.getElementById('sellerVoucherType').value = v.DiscountType || 'PERCENT';
    document.getElementById('sellerVoucherValue').value = v.DiscountValue ?? '';
    document.getElementById('sellerVoucherMin').value = v.MinOrderValue ?? 0;
    document.getElementById('sellerVoucherMax').value = v.MaxDiscount ?? 0;
    document.getElementById('sellerVoucherStart').value = (v.StartDate || '').replace(' ','T').slice(0,16);
    document.getElementById('sellerVoucherEnd').value = (v.EndDate || '').replace(' ','T').slice(0,16);
    document.getElementById('sellerVoucherQty').value = v.Quantity ?? 0;
    document.getElementById('sellerVoucherActive').value = v.IsActive ? '1' : '0';

    const selectedIds = new Set((v.ProductIds || []).map(Number));
    const allIds = sellerVoucherProducts.map(p => Number(p.id ?? p.ProductId));
    const isAll = allIds.length > 0 && allIds.every(pid => selectedIds.has(pid));
    const allBox = document.getElementById('sellerVoucherAllProducts');
    if (allBox) allBox.checked = isAll;
    toggleSellerVoucherAllProducts();
    if (!isAll) await loadSellerVoucherProducts(v.ProductIds || []);

    updateSellerVoucherTypeHint();
    clearSellerVoucherModalMessage();
    const btn = document.getElementById('btnSaveSellerVoucher');
    if (btn) btn.textContent = 'Cập nhật Voucher';
    const title = document.getElementById('sellerVoucherModalTitle');
    if (title) title.textContent = '🎟️ Sửa Voucher';
    document.getElementById('sellerVoucherModal')?.classList.add('show');
  } catch (e) {
    showSellerVoucherMessage('Không thể tải Voucher.');
  }
}

async function toggleSellerVoucher(id) {
  try {
    const r = await fetch('/api/voucher/' + id + '/toggle', {method:'POST'});
    const j = await r.json();
    showSellerVoucherMessage(j.message || 'Đã cập nhật trạng thái.', !!j.status);
    if (j.status) await renderSellerVouchers();
  } catch (e) { showSellerVoucherMessage('Không thể cập nhật trạng thái Voucher.'); }
}

async function xoaSellerVoucher(id) {
  if (!confirm('Xóa Voucher này? Voucher đã được sử dụng sẽ không thể xóa.')) return;
  try {
    const r = await fetch('/api/voucher/' + id, {method:'DELETE'});
    const j = await r.json();
    showSellerVoucherMessage(j.message || 'Đã xóa Voucher.', !!j.status);
    if (j.status) await renderSellerVouchers();
  } catch (e) { showSellerVoucherMessage('Không thể xóa Voucher.'); }
}

// VNPay redirect về /?payment_result=... thì báo kết quả cho người dùng.
(function hienThiKetQuaVNPay() {
  try {
    const params = new URLSearchParams(window.location.search);
    const ketQua = params.get('payment_result');
    if (!ketQua) return;
    const ma = params.get('error') || params.get('gateway_code');
    if (ketQua === 'success') {
      showToast('🎉 Thanh toán VNPay thành công! Đơn hàng đã được xác nhận.');
    } else {
      showToast('❌ Thanh toán VNPay chưa thành công' + (ma ? ` (${ma})` : '') + '. Vui lòng thử lại.');
    }
  } catch (e) { /* bỏ qua nếu trình duyệt cũ */ }
})();