"""Project-type requirement checklists used by ReqVanta."""

PROJECT_TYPES = ("Website", "Mobile Application", "Portfolio", "Branding Project")

CHECKLISTS = {
    "Website": [
        ("R01", "Pages and site structure", ("page", "pages", "home", "about", "services", "contact", "product page", "landing page", "navigation", "menu")),
        ("R02", "Features and functionality", ("login", "signup", "search", "cart", "checkout", "booking", "dashboard", "contact form", "gallery", "upload", "chat", "wishlist", "filter", "blog", "form")),
        ("R03", "Design direction and references", ("design", "layout", "theme", "colour", "color", "typography", "font", "reference", "inspiration", "responsive", "modern", "minimal")),
        ("R04", "Integrations and payment", ("payment", "gateway", "upi", "stripe", "razorpay", "api", "integration", "crm", "analytics", "email service")),
        ("R05", "Content and asset ownership", ("content", "copy", "text", "images", "photos", "assets", "ownership", "source code", "copyright", "client provides", "developer provides")),
        ("R06", "Delivery deadline", ("deadline", "deliver", "delivery", "launch", "due", "finish", "complete by", "within")),
        ("R07", "Budget", ("budget", "inr", "rs", "rupees", "usd", "eur", "price", "cost", "₹", "$")),
        ("R08", "Hosting and deployment", ("hosting", "domain", "deploy", "deployment", "server", "dns", "vercel", "netlify", "aws")),
        ("R09", "User roles and permissions", ("admin", "administrator", "user role", "permission", "access control", "moderator", "staff access")),
        ("R10", "Security and data handling", ("security", "secure", "privacy", "data", "encryption", "backup", "authentication", "authorization", "gdpr", "personal information")),
    ],
    "Mobile Application": [
        ("R01", "Platforms and device support", ("android", "ios", "iphone", "ipad", "mobile", "tablet", "cross platform", "device compatibility")),
        ("R02", "Core app features", ("login", "signup", "profile", "dashboard", "search", "booking", "chat", "upload", "camera", "location", "payment", "cart", "offline")),
        ("R03", "App interface and navigation", ("ui", "ux", "screen", "navigation", "wireframe", "prototype", "design", "theme", "accessibility")),
        ("R04", "Notifications and device capabilities", ("push notification", "push notifications", "notification", "notifications", "camera", "gps", "location", "bluetooth", "biometric", "fingerprint")),
        ("R05", "Backend and API integration", ("backend", "api", "database", "cloud", "sync", "integration", "firebase", "server")),
        ("R06", "Delivery deadline", ("deadline", "deliver", "delivery", "launch", "due", "finish", "complete by", "within")),
        ("R07", "Budget", ("budget", "inr", "rs", "rupees", "usd", "eur", "price", "cost", "₹", "$")),
        ("R08", "Publishing and release", ("play store", "app store", "publish", "release", "deployment", "beta", "testing")),
        ("R09", "User roles and permissions", ("admin", "administrator", "user role", "permission", "access control", "moderator", "staff access")),
        ("R10", "Security and data handling", ("security", "secure", "privacy", "data", "encryption", "backup", "authentication", "authorization", "personal information")),
    ],
    "Portfolio": [
        ("R01", "Profile and introduction", ("about me", "bio", "biography", "introduction", "profile", "summary")),
        ("R02", "Projects and case studies", ("project", "projects", "portfolio", "case study", "case studies", "work samples", "gallery")),
        ("R03", "Skills and experience", ("skills", "experience", "employment", "education", "certifications", "achievements")),
        ("R04", "Contact and social links", ("contact", "email", "phone", "linkedin", "github", "social links", "contact form")),
        ("R05", "Resume and downloadable files", ("resume", "résumé", "cv", "download", "pdf", "document")),
        ("R06", "Delivery deadline", ("deadline", "deliver", "delivery", "launch", "due", "finish", "complete by", "within")),
        ("R07", "Budget", ("budget", "inr", "rs", "rupees", "usd", "eur", "price", "cost", "₹", "$")),
        ("R08", "Visual style and responsiveness", ("design", "theme", "typography", "font", "colour", "color", "responsive", "mobile friendly", "reference")),
        ("R09", "Content and asset ownership", ("content", "copy", "text", "images", "photos", "assets", "ownership", "source code", "copyright", "client provides", "developer provides")),
        ("R10", "Security and data handling", ("security", "secure", "privacy", "data", "encryption", "backup", "authentication", "personal information")),
        ("R11", "User roles and permissions", ("admin", "administrator", "editor", "viewer", "collaborator", "team access", "permissions", "access control", "cms access")),
    ],
    "Branding Project": [
        ("R01", "Logo and visual identity", ("logo", "wordmark", "logomark", "brand mark", "identity", "visual identity")),
        ("R02", "Colour palette and typography", ("colour palette", "color palette", "brand colours", "brand colors", "typography", "font", "typeface")),
        ("R03", "Brand guidelines and usage", ("brand guideline", "brand guidelines", "style guide", "usage rules", "brand book", "guideline")),
        ("R04", "Audience and positioning", ("target audience", "audience", "customer", "customers", "young customers", "positioning", "brand voice", "tone", "market")),
        ("R05", "Brand assets and deliverables", ("business card", "letterhead", "packaging", "social media", "stationery", "mockup", "source file", "vector", "deliverables")),
        ("R06", "Delivery deadline", ("deadline", "deliver", "delivery", "launch", "due", "finish", "complete by", "within")),
        ("R07", "Budget", ("budget", "inr", "rs", "rupees", "usd", "eur", "price", "cost", "₹", "$")),
        ("R08", "Reference and creative direction", ("reference", "inspiration", "competitor", "moodboard", "mood board", "style", "design direction")),
        ("R09", "Content and asset ownership", ("content", "copy", "text", "images", "assets", "client provides", "developer provides", "ownership", "source code", "copyright")),
        ("R10", "Security and file ownership", ("security", "secure", "privacy", "source file", "ownership", "license", "licence", "copyright", "trademark", "source file")),
        ("R11", "User roles and permissions", ("admin", "administrator", "editor", "viewer", "collaborator", "team access", "permissions", "access control", "asset access")),
    ],
}

# Common user spelling variants are normalized before classification. This is intentionally
# conservative: it does not use fuzzy matching that could silently change client meaning.
SPELLING_NORMALIZATIONS = {
    "web site": "website", "web-site": "website", "ecommerce": "e-commerce",
    "e commerse": "e-commerce", "ecomerce": "e-commerce", "mobil app": "mobile app",
    "notifcation": "notification", "notificaton": "notification", "authenication": "authentication",
    "authentification": "authentication", "permision": "permission", "permisson": "permission",
    "calender": "calendar", "recieve": "receive", "recieved": "received",
    "delivary": "delivery", "delevary": "delivery", "dead line": "deadline",
    "buisness": "business", "brading": "branding", "log in": "login", "log-in": "login",
    "sign up": "signup", "sign-up": "signup", "colour pallete": "colour palette",
    "colur": "colour", "responisve": "responsive", "responsiv": "responsive",
}

SYNONYMS = {
    "login": ("sign in", "signin", "log on", "authentication"),
    "signup": ("register", "registration", "create account", "account creation"),
    "payment": ("checkout", "pay", "billing", "transaction", "upi", "payment gateway"),
    "notification": ("alert", "push message", "reminder", "email notification"),
    "deadline": ("due date", "target date", "delivery date", "launch date", "go live"),
    "budget": ("spending limit", "cost limit", "project cost", "estimated cost"),
    "permission": ("access rights", "role based access", "user roles", "authorization"),
    "content": ("copy", "written material", "text", "photos", "images", "media assets"),
}
