"""Bilingual (English / Khmer) UI strings."""
from __future__ import annotations

EN: dict[str, str] = {
    "menu.home": "🏠 Home",
    "menu.shop": "🛍️ Shop",
    "menu.search": "🔍 Search",
    "menu.categories": "📂 Categories",
    "menu.cart": "🛒 My Cart",
    "menu.orders": "📦 My Orders",
    "menu.favorites": "❤️ Favorites",
    "menu.promotions": "🎁 Promotions",
    "menu.contact": "📞 Contact",
    "menu.account": "👤 Account",
    "menu.language": "🌐 Language",
    "welcome": (
        "👋 <b>Welcome to {store}!</b>\n\n"
        "Quality products, secure ABA KHQR payments and delivery across Cambodia.\n"
        "Tap a button below to start shopping."
    ),
    "home.featured": "⭐ <b>Featured products</b>",
    "menu.title": "🏠 <b>Main menu</b>\nWhat would you like to do?",
    "shop.title": "🛍️ <b>Shop</b>",
    "shop.empty": "No products found yet.",
    "shop.page": "Page {page}/{pages}",
    "search.prompt": "🔍 Send the product name, SKU or keyword you are looking for.\n\nType /cancel to go back.",
    "search.cancel": "Search cancelled.",
    "search.empty": "😕 No products matched <b>{query}</b>.",
    "search.results": "🔍 Results for <b>{query}</b> ({total})",
    "categories.title": "📂 <b>Browse categories</b>",
    "categories.empty": "No categories available.",
    "category.empty": "No products in this category yet.",
    "product.price": "Price",
    "product.sale": "Sale price",
    "product.save": "You save {amount}",
    "product.stock": "In stock: {stock}",
    "product.out_of_stock": "Out of stock",
    "product.digital": "Digital download",
    "product.sku": "SKU: {sku}",
    "btn.add_cart": "🛒 Add to cart",
    "btn.buy_now": "⚡ Buy now",
    "btn.details": "Details",
    "btn.favorite": "🤍 Save",
    "btn.unfavorite": "❤️ Saved",
    "btn.back": "⬅️ Back",
    "btn.main_menu": "🏠 Main menu",
    "btn.next": "Next ➡️",
    "btn.prev": "⬅️ Previous",
    "btn.checkout": "✅ Checkout",
    "btn.clear_cart": "🗑 Clear cart",
    "btn.coupon": "🎟️ Coupon code",
    "btn.remove": "✖️",
    "btn.pay_now": "💳 Pay now",
    "btn.cancel": "✖️ Cancel",
    "btn.confirm": "✅ Confirm order",
    "btn.skip": "⏭ Skip",
    "btn.share_phone": "📱 Share my phone number",
    "btn.retry": "🔄 Try again",
    "btn.view_order": "📦 View order",
    "cart.empty": "🛒 Your cart is empty.\nBrowse the shop to add products.",
    "cart.title": "🛒 <b>Your cart</b>",
    "cart.subtotal": "Subtotal",
    "cart.discount": "Discount",
    "cart.delivery": "Delivery",
    "cart.delivery_free": "Free",
    "cart.total": "Total",
    "cart.coupon_applied": "🎟️ Coupon <b>{code}</b> applied: −{discount}",
    "cart.coupon_none": "No coupon applied.",
    "cart.updated": "Cart updated.",
    "cart.removed": "Product removed.",
    "cart.cleared": "Cart cleared.",
    "cart.saved_note": "Prices update live with the latest discounts.",
    "coupon.prompt": "🎟️ Send your coupon code.\n\nType /cancel to go back.",
    "coupon.invalid": "⚠️ {error}",
    "checkout.name": "👤 <b>Checkout · Step 1 of 5</b>\n\nPlease send your full name for delivery.",
    "checkout.phone": "📱 <b>Step 2 of 5</b>\n\nSend your phone number, or tap the button to share it.",
    "checkout.phone_invalid": "⚠️ Please send a valid phone number (8–15 digits).",
    "checkout.address": "🏠 <b>Step 3 of 5</b>\n\nSend your delivery address (house, street, sangkat).",
    "checkout.province": "🗺️ <b>Step 4 of 5</b>\n\nSend your province or city.",
    "checkout.notes": "📝 <b>Step 5 of 5</b>\n\nAny delivery notes? You can skip this step.",
    "checkout.currency": "💱 <b>Choose payment currency</b>\n\nABA supports USD and KHR.",
    "checkout.confirm": "🧾 <b>Order summary</b>\n\n{summary}\n\nTap <b>Confirm order</b> to create your ABA KHQR payment.",
    "checkout.name_short": "Name must be at least 2 characters.",
    "checkout.creating": "⏳ Creating your order and QR code…",
    "order.created": "✅ <b>Order #{number} created</b>\n\nAmount: <b>{amount}</b>\nOrder ID: <code>{number}</code>",
    "payment.title": "💳 <b>Pay with ABA KHQR</b>",
    "payment.caption": (
        "🧾 Order <b>#{number}</b>\n"
        "Amount: <b>{amount}</b>\n"
        "Status: {status}\n\n"
        "1️⃣ Open your banking app\n"
        "2️⃣ Scan this KHQR code\n"
        "3️⃣ Confirm the payment\n\n"
        "The order is confirmed automatically once ABA notifies us."
    ),
    "payment.test_mode": "🧪 Test mode: ABA is not configured, so this QR is a local demo.",
    "payment.check": "🔎 I have paid — check now",
    "payment.open": "🏦 Open ABA checkout",
    "payment.pending": "⏳ Payment not confirmed yet. Scan the QR and try again in a few seconds.",
    "payment.paid": "🎉 Payment confirmed! Your order is now being prepared.",
    "payment.expired": "⌛ This QR has expired. Tap below to generate a new one.",
    "payment.failed": "❌ Payment failed or was cancelled. You can retry.",
    "orders.title": "📦 <b>My orders</b>",
    "orders.empty": "You have not placed any orders yet.",
    "order.detail": (
        "📦 <b>Order #{number}</b>\n"
        "Status: {status}\n"
        "Placed: {date}\n\n"
        "{items}\n"
        "Subtotal: {subtotal}\n"
        "Discount: −{discount}\n"
        "Delivery: {delivery}\n"
        "Total: <b>{total}</b>\n"
        "{payment}"
    ),
    "order.payment_line": "\n💳 Payment: <b>{status}</b>",
    "order.tracking": "\n🚚 {courier} · <code>{tracking}</code>",
    "order.pay": "💳 Pay now",
    "order.support": "📞 Support",
    "favorites.title": "❤️ <b>Your favorites</b>",
    "favorites.empty": "No favorites yet. Tap 🤍 Save on any product.",
    "favorites.added": "❤️ Added to favorites.",
    "favorites.removed": "🤍 Removed from favorites.",
    "promos.title": "🎁 <b>Promotions & coupons</b>",
    "promos.empty": "No active promotions right now. Check back soon!",
    "promo.line": "🎟️ <code>{code}</code> — {description}\nMin spend ${min} · expires {expires}",
    "contact.text": (
        "📞 <b>Contact us</b>\n\n"
        "Telegram: {telegram}\n"
        "Phone: {phone}\n"
        "Email: {email}\n"
        "Address: {address}\n\n"
        "We usually reply within a few hours."
    ),
    "account.text": (
        "👤 <b>My account</b>\n\n"
        "Name: {name}\n"
        "Telegram ID: <code>{telegram_id}</code>\n"
        "Phone: {phone}\n"
        "Language: {language}\n"
        "Orders: {orders}\n"
        "Total spent: <b>${spent}</b>"
    ),
    "account.no_phone": "not set",
    "language.title": "🌐 <b>Language / ភាសា</b>\nChoose your preferred language.",
    "language.saved": "✅ Language updated.",
    "status.pending": "🕓 Pending",
    "status.waiting_for_payment": "⏳ Waiting for payment",
    "status.paid": "💰 Paid",
    "status.confirmed": "✅ Confirmed",
    "status.processing": "⚙️ Processing",
    "status.packing": "📦 Packing",
    "status.shipping": "🚚 Shipping",
    "status.completed": "🎉 Completed",
    "status.cancelled": "❌ Cancelled",
    "status.refunded": "💸 Refunded",
    "status.payment_failed": "⚠️ Payment failed",
    "error.generic": "Something went wrong. Please try again or contact support.",
    "error.stock": "⚠️ {error}",
    "action.cancelled": "Action cancelled.",
    "digital.delivered": "📥 Your download: {url}",
}

KM: dict[str, str] = {
    "menu.home": "🏠 ទំព័រដើម",
    "menu.shop": "🛍️ ផលិតផល",
    "menu.search": "🔍 ស្វែងរក",
    "menu.categories": "📂 ប្រភេទ",
    "menu.cart": "🛒 កន្ត្រក",
    "menu.orders": "📦 ការបញ្ជាទិញ",
    "menu.favorites": "❤️ ចំណូលចិត្ត",
    "menu.promotions": "🎁 ប្រូម៉ូសិន",
    "menu.contact": "📞 ទំនាក់ទំនង",
    "menu.account": "👤 គណនី",
    "menu.language": "🌐 ភាសា",
    "welcome": (
        "👋 <b>សូមស្វាគមន៍មកកាន់ {store}!</b>\n\n"
        "ផលិតផលគុណភាពខ្ពស់ ការបង់ប្រាក់តាម ABA KHQR និងការដឹកជញ្ជូនទូទាំងកម្ពុជា ។\n"
        "សូមចុចប៊ូតុងខាងក្រោមដើម្បីចាប់ផ្តើម ។"
    ),
    "home.featured": "⭐ <b>ផលិតផលពិសេស</b>",
    "menu.title": "🏠 <b>ម៉ឺនុយមេ</b>\nតើអ្នកចង់ធ្វើអ្វី?",
    "shop.title": "🛍️ <b>ផលិតផល</b>",
    "shop.empty": "មិនទាន់មានផលិតផលនៅឡើយ ។",
    "shop.page": "ទំព័រ {page}/{pages}",
    "search.prompt": "🔍 សូមផ្ញើឈ្មោះផលិតផល ឬពាក្យគន្លឹះដែលអ្នកចង់ស្វែងរក ។\n\nវាយ /cancel ដើម្បីត្រឡប់ក្រោយ ។",
    "search.cancel": "បានបោះបង់ការស្វែងរក ។",
    "search.empty": "😕 រកមិនឃើញផលិតផលសម្រាប់ <b>{query}</b> ។",
    "search.results": "🔍 លទ្ធផលសម្រាប់ <b>{query}</b> ({total})",
    "categories.title": "📂 <b>ជ្រើសរើសប្រភេទ</b>",
    "categories.empty": "មិនមានប្រភេទទេ ។",
    "category.empty": "មិនទាន់មានផលិតផលក្នុងប្រភេទនេះ ។",
    "product.price": "តម្លៃ",
    "product.sale": "តម្លៃបញ្ចុះ",
    "product.save": "សន្សំ {amount}",
    "product.stock": "ស្តុក: {stock}",
    "product.out_of_stock": "អស់ស្តុក",
    "product.digital": "ឯកសារឌីជីថល",
    "product.sku": "SKU: {sku}",
    "btn.add_cart": "🛒 ដាក់ក្នុងកន្ត្រក",
    "btn.buy_now": "⚡ ទិញភ្លាម",
    "btn.details": "ព័ត៌មាន",
    "btn.favorite": "🤍 រក្សាទុក",
    "btn.unfavorite": "❤️ បានរក្សាទុក",
    "btn.back": "⬅️ ត្រឡប់",
    "btn.main_menu": "🏠 ម៉ឺនុយមេ",
    "btn.next": "បន្ទាប់ ➡️",
    "btn.prev": "⬅️ មុន",
    "btn.checkout": "✅ ទូទាត់",
    "btn.clear_cart": "🗑 សម្អាតកន្ត្រក",
    "btn.coupon": "🎟️ កូដបញ្ចុះតម្លៃ",
    "btn.remove": "✖️",
    "btn.pay_now": "💳 បង់ប្រាក់",
    "btn.cancel": "✖️ បោះបង់",
    "btn.confirm": "✅ បញ្ជាក់ការបញ្ជាទិញ",
    "btn.skip": "⏭ រំលង",
    "btn.share_phone": "📱 ចែករំលែកលេខទូរស័ព្ទ",
    "btn.retry": "🔄 ព្យាយាមម្តងទៀត",
    "btn.view_order": "📦 មើលការបញ្ជាទិញ",
    "cart.empty": "🛒 កន្ត្រករបស់អ្នកទទេ ។\nសូមជ្រើសរើសផលិតផលពីហាង ។",
    "cart.title": "🛒 <b>កន្ត្រករបស់អ្នក</b>",
    "cart.subtotal": "សរុបរង",
    "cart.discount": "បញ្ចុះតម្លៃ",
    "cart.delivery": "ដឹកជញ្ជូន",
    "cart.delivery_free": "ឥតគិតថ្លៃ",
    "cart.total": "សរុប",
    "cart.coupon_applied": "🎟️ បានប្រើកូដ <b>{code}</b>: −{discount}",
    "cart.coupon_none": "មិនបានប្រើកូដបញ្ចុះតម្លៃ ។",
    "cart.updated": "បានធ្វើបច្ចុប្បន្នភាពកន្ត្រក ។",
    "cart.removed": "បានលុបផលិតផល ។",
    "cart.cleared": "បានសម្អាតកន្ត្រក ។",
    "cart.saved_note": "តម្លៃត្រូវបានធ្វើបច្ចុប្បន្នភាពតាមការបញ្ចុះតម្លៃថ្មី ។",
    "coupon.prompt": "🎟️ សូមផ្ញើកូដបញ្ចុះតម្លៃ ។\n\nវាយ /cancel ដើម្បីត្រឡប់ក្រោយ ។",
    "coupon.invalid": "⚠️ {error}",
    "checkout.name": "👤 <b>ទូទាត់ · ជំហាន 1/5</b>\n\nសូមផ្ញើឈ្មោះពេញរបស់អ្នកសម្រាប់ការដឹកជញ្ជូន ។",
    "checkout.phone": "📱 <b>ជំហាន 2/5</b>\n\nសូមផ្ញើលេខទូរស័ព្ទ ឬចុចប៊ូតុងខាងក្រោម ។",
    "checkout.phone_invalid": "⚠️ សូមផ្ញើលេខទូរស័ព្ទត្រឹមត្រូវ (8–15 ខ្ទង់) ។",
    "checkout.address": "🏠 <b>ជំហាន 3/5</b>\n\nសូមផ្ញើអាសយដ្ឋានដឹកជញ្ជូន (ផ្ទះ ផ្លូវ សង្កាត់) ។",
    "checkout.province": "🗺️ <b>ជំហាន 4/5</b>\n\nសូមផ្ញើខេត្ត ឬក្រុងរបស់អ្នក ។",
    "checkout.notes": "📝 <b>ជំហាន 5/5</b>\n\nមានចំណាំសម្រាប់ការដឹកជញ្ជូន? អ្នកអាចរំលងបាន ។",
    "checkout.currency": "💱 <b>ជ្រើសរើសរូបិយប័ណ្ណ</b>\n\nABA គាំទ្រ USD និង KHR ។",
    "checkout.confirm": "🧾 <b>សេចក្តីសង្ខេប</b>\n\n{summary}\n\nចុច <b>បញ្ជាក់ការបញ្ជាទិញ</b> ដើម្បីបង្កើត QR បង់ប្រាក់ ABA ។",
    "checkout.name_short": "ឈ្មោះត្រូវមានយ៉ាងតិច 2 តួអក្សរ ។",
    "checkout.creating": "⏳ កំពុងបង្កើតការបញ្ជាទិញ និង QR…",
    "order.created": "✅ <b>ការបញ្ជាទិញ #{number} បានបង្កើត</b>\n\nចំនួនទឹកប្រាក់: <b>{amount}</b>\nលេខកូដ: <code>{number}</code>",
    "payment.title": "💳 <b>បង់ប្រាក់តាម ABA KHQR</b>",
    "payment.caption": (
        "🧾 ការបញ្ជាទិញ <b>#{number}</b>\n"
        "ចំនួនទឹកប្រាក់: <b>{amount}</b>\n"
        "ស្ថានភាព: {status}\n\n"
        "1️⃣ បើកកម្មវិធីធនាគាររបស់អ្នក\n"
        "2️⃣ ស្កេនកូដ KHQR នេះ\n"
        "3️⃣ បញ្ជាក់ការបង់ប្រាក់\n\n"
        "ការបញ្ជាទិញនឹងត្រូវបញ្ជាក់ដោយស្វ័យប្រវត្តិ នៅពេល ABA ជូនដំណឹង ។"
    ),
    "payment.test_mode": "🧪 មុខងារសាកល្បង: ABA មិនទាន់បានកំណត់ ដូច្នេះ QR នេះគឺសម្រាប់សាកល្បងតែប៉ុណ្ណោះ ។",
    "payment.check": "🔎 ខ្ញុំបានបង់ — ពិនិត្យឥឡូវ",
    "payment.open": "🏦 បើក ABA checkout",
    "payment.pending": "⏳ មិនទាន់បានបញ្ជាក់ការបង់ប្រាក់ ។ សូមស្កេន QR ហើយព្យាយាមម្តងទៀត ។",
    "payment.paid": "🎉 ការបង់ប្រាក់បានបញ្ជាក់! ការបញ្ជាទិញកំពុងត្រូវបានរៀបចំ ។",
    "payment.expired": "⌛ QR នេះផុតកំណត់ហើយ ។ ចុចខាងក្រោមដើម្បីបង្កើតថ្មី ។",
    "payment.failed": "❌ ការបង់ប្រាក់បរាជ័យ ឬត្រូវបានបោះបង់ ។ អ្នកអាចព្យាយាមម្តងទៀត ។",
    "orders.title": "📦 <b>ការបញ្ជាទិញរបស់ខ្ញុំ</b>",
    "orders.empty": "អ្នកមិនទាន់មានការបញ្ជាទិញនៅឡើយ ។",
    "order.detail": (
        "📦 <b>ការបញ្ជាទិញ #{number}</b>\n"
        "ស្ថានភាព: {status}\n"
        "កាលបរិច្ឆេទ: {date}\n\n"
        "{items}\n"
        "សរុបរង: {subtotal}\n"
        "បញ្ចុះតម្លៃ: −{discount}\n"
        "ដឹកជញ្ជូន: {delivery}\n"
        "សរុប: <b>{total}</b>\n"
        "{payment}"
    ),
    "order.payment_line": "\n💳 ការបង់ប្រាក់: <b>{status}</b>",
    "order.tracking": "\n🚚 {courier} · <code>{tracking}</code>",
    "order.pay": "💳 បង់ប្រាក់ឥឡូវ",
    "order.support": "📞 ជំនួយ",
    "favorites.title": "❤️ <b>ចំណូលចិត្តរបស់អ្នក</b>",
    "favorites.empty": "មិនទាន់មានចំណូលចិត្ត ។ ចុច 🤍 រក្សាទុក លើផលិតផលណាមួយ ។",
    "favorites.added": "❤️ បានបន្ថែមទៅចំណូលចិត្ត ។",
    "favorites.removed": "🤍 បានលុបចេញពីចំណូលចិត្ត ។",
    "promos.title": "🎁 <b>ប្រូម៉ូសិន និងកូដបញ្ចុះតម្លៃ</b>",
    "promos.empty": "មិនមានប្រូម៉ូសិនសកម្មទេ ។ សូមត្រឡប់មកវិញពេលក្រោយ!",
    "promo.line": "🎟️ <code>{code}</code> — {description}\nទិញយ៉ាងតិច ${min} · ផុតកំណត់ {expires}",
    "contact.text": (
        "📞 <b>ទំនាក់ទំនងយើង</b>\n\n"
        "តេឡេក្រាម: {telegram}\n"
        "ទូរស័ព្ទ: {phone}\n"
        "អ៊ីមែល: {email}\n"
        "អាសយដ្ឋាន: {address}\n\n"
        "យើងតបជាធម្មតាក្នុងរយៈពេលពីរបីម៉ោង ។"
    ),
    "account.text": (
        "👤 <b>គណនីរបស់ខ្ញុំ</b>\n\n"
        "ឈ្មោះ: {name}\n"
        "តេឡេក្រាម ID: <code>{telegram_id}</code>\n"
        "ទូរស័ព្ទ: {phone}\n"
        "ភាសា: {language}\n"
        "ការបញ្ជាទិញ: {orders}\n"
        "ចំណាយសរុប: <b>${spent}</b>"
    ),
    "account.no_phone": "មិនបានកំណត់",
    "language.title": "🌐 <b>ភាសា / Language</b>\nសូមជ្រើសរើសភាសារបស់អ្នក ។",
    "language.saved": "✅ បានផ្លាស់ប្តូរភាសា ។",
    "status.pending": "🕓 កំពុងរង់ចាំ",
    "status.waiting_for_payment": "⏳ រង់ចាំការបង់ប្រាក់",
    "status.paid": "💰 បានបង់ប្រាក់",
    "status.confirmed": "✅ បានបញ្ជាក់",
    "status.processing": "⚙️ កំពុងរៀបចំ",
    "status.packing": "📦 កំពុងវេចខ្ចប់",
    "status.shipping": "🚚 កំពុងដឹកជញ្ជូន",
    "status.completed": "🎉 បានបញ្ចប់",
    "status.cancelled": "❌ បានបោះបង់",
    "status.refunded": "💸 បានសងប្រាក់វិញ",
    "status.payment_failed": "⚠️ ការបង់ប្រាក់បរាជ័យ",
    "error.generic": "មានបញ្ហា ។ សូមព្យាយាមម្តងទៀត ឬទាក់ទងជំនួយ ។",
    "error.stock": "⚠️ {error}",
    "action.cancelled": "បានបោះបង់សកម្មភាព ។",
    "digital.delivered": "📥 ឯកសាររបស់អ្នក: {url}",
}

STRINGS = {"en": EN, "km": KM}
LANG_NAMES = {"en": "English 🇬🇧", "km": "ខ្មែរ 🇰🇭"}


def t(lang: str, key: str, **kwargs) -> str:
    table = STRINGS.get(lang) or EN
    template = table.get(key) or EN.get(key) or key
    try:
        return template.format(**kwargs)
    except (KeyError, IndexError):
        return template


def product_name(product, lang: str) -> str:
    if lang == "km" and getattr(product, "name_km", None):
        return product.name_km
    return product.name


def product_description(product, lang: str) -> str | None:
    if lang == "km" and getattr(product, "description_km", None):
        return product.description_km
    return product.description
