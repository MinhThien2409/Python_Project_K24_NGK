# -*- coding: utf-8 -*-
"""Tao file Selenium IDE TC-350 thanh 4 test nho S1-S4.

Phong cach y chang file mau nguoi dung gui: UUID cho moi command, comment trong,
executeScript gan gia tri + dispatch input/change, assert bien = true/gia tri.

S1 - Dang nhap Customer va kiem phien
S2 - Them san pham vao gio (toast + so luong + thanh tien)
S3 - Badge gio hang tang dung 1 don vi
S4 - Mo gio hang va kiem danh sach mon
(S5 = TC-371 nam o file rieng pobby_tc371_cap_nhat_mon_khong_co.side)

Moi test tu login, tu chuan bi va tu don dep -> chay lai duoc nhieu lan.
"""
import json
import uuid
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / 'tests' / 'selenium' / \
    'pobby_tc350_them_san_pham_vao_gio.side'

SET_INPUT = ("var e=document.getElementById('%s'); e.focus(); e.value='%s'; "
             "e.dispatchEvent(new Event('input',{bubbles:true})); "
             "e.dispatchEvent(new Event('change',{bubbles:true})); return e.value;")

CART_LOOKUP = (
    "var p=new XMLHttpRequest(); p.open('GET','/api/phien',false); p.send(); "
    "var uid=JSON.parse(p.responseText).data.ma_user; "
    "var c=new XMLHttpRequest(); c.open('GET','/api/gio-hang/'+uid,false); c.send(); "
    "var j=JSON.parse(c.responseText); "
    "var it=(j.data||[]).find(function(i){return String(i.ProductId)==='1';}); "
)

POST_SYNC = (
    "function post(url,body){var x=new XMLHttpRequest();x.open('POST',url,false);"
    "x.setRequestHeader('Content-Type','application/json');x.send(JSON.stringify(body));"
    "try{return JSON.parse(x.responseText);}catch(e){return {status:false};}}"
)


def new_test(name):
    return {'id': str(uuid.uuid4()), 'name': name, 'commands': []}


def c(test, command, target='', value=''):
    test['commands'].append({
        'id': str(uuid.uuid4()),
        'comment': '',
        'command': command,
        'target': target,
        'targets': [],
        'value': value,
    })


def login(test):
    c(test, 'open', '/')
    c(test, 'executeScript', 'localStorage.clear(); sessionStorage.clear();')
    c(test, 'open', '/')
    c(test, 'pause', '1500')
    c(test, 'click', 'id=hdrAuthBtn')
    c(test, 'pause', '500')
    c(test, 'executeScript', SET_INPUT % ('loginUsername', 'khach1'))
    c(test, 'executeScript', SET_INPUT % ('loginPass', '123456'))
    c(test, 'click', 'css=#formLogin .btn-submit')
    c(test, 'pause', '3500')
    c(test, 'executeScript',
      "return getComputedStyle(document.getElementById('userInterface')).display;", 'ui')
    c(test, 'assert', 'ui', 'block')


def prepare(test):
    """ProductId=1 co dung 1 mon trong gio; luu don gia ban dau."""
    # xoa roi them la chac chan 1 mon: cap-nhat 1 -> 1 bi DAO tra False (rowcount=0)
    c(test, 'executeScript',
      POST_SYNC +
      "post('/api/gio-hang/xoa',{ProductId:1});"
      "var r=post('/api/gio-hang/them',{ProductId:1,Quantity:1,UnitPrice:32000000});"
      "return r.status===true?'ok':'fail';", 'datDieuKien')
    c(test, 'assert', 'datDieuKien', 'ok')
    c(test, 'executeScript', CART_LOOKUP + "return it?String(it.UnitPrice):'0';", 'donGia')
    # cap nhat DB bang XHR nen badge con cu: goi lai load gio truoc khi doc badge
    c(test, 'executeScript', "loadCartFromServer(); return 'ok';")
    c(test, 'pause', '1000')


def add_from_detail(test):
    """Mo chi tiet SP ton 10, nhap 1, bam them vao gio."""
    c(test, 'executeScript', "openProductDetail(1); return 'ok';", 'moChiTiet')
    c(test, 'assert', 'moChiTiet', 'ok')
    c(test, 'waitForElementVisible', 'css=#detailQtyInput', '10000')
    c(test, 'executeScript', SET_INPUT % ('detailQtyInput', '1'), 'soLuongNhap')
    c(test, 'assert', 'soLuongNhap', '1')
    # bam bang JS cho on dinh (Selenium click sometimes bi chan boi modal animation)
    c(test, 'executeScript',
      "var b=document.querySelector('#productDetailModal .checkout-btn'); "
      "if(!b) return 'fail'; b.click(); return 'ok';", 'clickThem')
    c(test, 'assert', 'clickThem', 'ok')


def cleanup(test):
    c(test, 'executeScript',
      POST_SYNC +
      "post('/api/gio-hang/xoa',{ProductId:1}); return 'ok';", 'donDep')
    c(test, 'assert', 'donDep', 'ok')
    c(test, 'executeScript', CART_LOOKUP + "return it?String(it.Quantity):'0';", 'qtySauDonDep')
    c(test, 'assert', 'qtySauDonDep', '0')


# ------------------------------------------------------------------ S1 ---
s1 = new_test('S1 Dang nhap Customer va kiem phien')
login(s1)
c(s1, 'executeScript',
  "var x=new XMLHttpRequest(); x.open('GET','/api/phien',false); x.send(); "
  "var j=JSON.parse(x.responseText); return j.status===true && "
  "String(j.data.ma_user)==='6';", 'phienOk')
c(s1, 'assert', 'phienOk', 'true')
c(s1, 'waitForElementVisible', 'css=.add-cart-btn', '10000')
c(s1, 'executeScript',
  "return document.querySelectorAll('.add-cart-btn').length > 0;", 'gridOk')
c(s1, 'assert', 'gridOk', 'true')

# ------------------------------------------------------------------ S2 ---
s2 = new_test('S2 Them san pham vao gio')
login(s2)
prepare(s2)
add_from_detail(s2)
c(s2, 'pause', '500')
c(s2, 'executeScript',
  "return document.getElementById('toast').textContent.indexOf('Đã thêm vào giỏ hàng!') >= 0;",
  'thongBaoOk')
c(s2, 'assert', 'thongBaoOk', 'true')
c(s2, 'pause', '1500')
c(s2, 'executeScript', CART_LOOKUP + "return it?String(it.Quantity):'0';", 'soLuongGio')
c(s2, 'assert', 'soLuongGio', '2')
c(s2, 'executeScript',
  CART_LOOKUP +
  "return it ? (Number(it.Quantity)===2 && "
  "Number(it.Quantity)*Number(it.UnitPrice) === 2*Number(${donGia})) : false;",
  'thanhTienOk')
c(s2, 'assert', 'thanhTienOk', 'true')
c(s2, 'executeScript', "openCart(); return 'ok';", 'moGio')
c(s2, 'assert', 'moGio', 'ok')
c(s2, 'pause', '3000')
cleanup(s2)

# ------------------------------------------------------------------ S3 ---
s3 = new_test('S3 Badge gio hang tang dung 1')
login(s3)
prepare(s3)
c(s3, 'storeText', 'id=cartBadge', 'truoc')
add_from_detail(s3)
c(s3, 'pause', '2000')
c(s3, 'storeText', 'id=cartBadge', 'sau')
c(s3, 'executeScript', "return Number(${sau}) - Number(${truoc});", 'delta')
c(s3, 'assert', 'delta', '1')
cleanup(s3)

# ------------------------------------------------------------------ S4 ---
s4 = new_test('S4 Mo gio hang va kiem danh sach mon')
login(s4)
prepare(s4)
c(s4, 'executeScript', "openCart(); return 'ok';", 'moGio')
c(s4, 'assert', 'moGio', 'ok')
c(s4, 'waitForElementVisible', 'css=#cartOverlay.show', '5000')
c(s4, 'assertElementPresent', 'css=#cartItemsList')
c(s4, 'executeScript',
  "return document.getElementById('cartItemsList').children.length > 0;", 'coMon')
c(s4, 'assert', 'coMon', 'true')
c(s4, 'executeScript',
  "var t=document.getElementById('cartTotalText').textContent; return t!=='0đ' && t.length>0;",
  'coTongTien')
c(s4, 'assert', 'coTongTien', 'true')
c(s4, 'pause', '3000')
cleanup(s4)

TESTS = [s1, s2, s3, s4]

DOC = {
    'id': str(uuid.uuid4()),
    'version': '2.0',
    'name': 'Pobby TC-350 (S1-S4)',
    'url': 'http://127.0.0.1:5000',
    'tests': TESTS,
    'suites': [{
        'id': str(uuid.uuid4()),
        'name': 'Default Suite',
        'persistSession': False,
        'parallel': False,
        'timeout': 300,
        'tests': [t['id'] for t in TESTS],
    }],
    'urls': ['http://127.0.0.1:5000'],
    'plugins': [],
}

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(DOC, ensure_ascii=False, indent=2), encoding='utf-8')
print('SAVED:', OUT)
for t in TESTS:
    print(' ', t['name'], '-', len(t['commands']), 'lenh')
