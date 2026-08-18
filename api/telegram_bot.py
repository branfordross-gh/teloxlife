import os
import logging
from datetime import datetime
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

logger = logging.getLogger(__name__)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")

_application = None

def get_application() -> Application:
    global _application
    if _application is None:
        if not TOKEN:
            logger.warning("TELEGRAM_BOT_TOKEN not configured")
            return None
        _application = Application.builder().token(TOKEN).build()
        _application.add_handler(CommandHandler("start", _start_command))
        _application.add_handler(CommandHandler("help", _help_command))
        _application.add_handler(CommandHandler("contact", _contact_command))
        _application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, _handle_message))
    return _application

async def _start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await update.message.reply_text(
        f"Welcome to TeloxLife, {user.first_name}! 🤖\n\n"
        "I'm your AI receptionist. I can help you with:\n\n"
        "💊 Products & Services\n"
        "📦 Orders & Shipping\n"
        "🔐 Account Support\n"
        "📬 Contact Info\n\n"
        "Just type your question below, or use /help to see all commands."
    )

async def _help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Here's what I can do:\n\n"
        "/start - Start over\n"
        "/help - Show this message\n"
        "/contact - Contact our support team\n\n"
        "Or just ask me anything about TeloxLife!"
    )

async def _contact_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📧 Email", url="mailto:info@teloxlife.com")],
        [InlineKeyboardButton("🌐 Webmail", url="https://email.teloxlife.com")],
        [InlineKeyboardButton("📝 Contact Form", url="https://teloxlife.com/static/contact.html")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "Our support channels:\n\n"
        "📧 Email: info@teloxlife.com\n"
        "🌐 Webmail: email.teloxlife.com\n"
        "📝 Contact form on our website",
        reply_markup=reply_markup
    )

async def _handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip().lower()

    msg = _match_faq(text)
    if msg:
        await update.message.reply_text(msg)
        return

    context.user_data.setdefault("pending_inquiry", True)
    context.user_data["inquiry_text"] = update.message.text
    keyboard = [
        [InlineKeyboardButton("📧 Send via Email", callback_data="send_inquiry")],
        [InlineKeyboardButton("📝 Contact Form", url="https://teloxlife.com/static/contact.html")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "I'll forward your question to our support team.\n"
        "They typically respond within 24 hours.\n\n"
        "Or you can reach us directly:",
        reply_markup=reply_markup
    )

def _match_faq(text: str) -> str:
    faqs = [
        (["product", "service", "what is teloxlife", "about"],
         "TeloxLife offers advanced biotechnology wellness products with a rewards network. "
         "Visit https://teloxlife.com to learn more!"),
        (["order", "shipping", "delivery", "track"],
         "For order inquiries, please email info@teloxlife.com with your order number, "
         "and our team will assist you promptly."),
        (["account", "login", "password", "sign in", "signin"],
         "For account help, visit https://teloxlife.com and use the login page. "
         "You can reset your password there or contact support at info@teloxlife.com."),
        (["refund", "return", "cancel"],
         "For refund or return requests, please email info@teloxlife.com with your order details."),
        (["price", "pricing", "cost", "buy", "purchase"],
         "Visit https://teloxlife.com to view our product catalog and pricing information."),
        (["contact", "support", "help", "human", "agent"],
         "You can reach our support team at:\n"
         "📧 info@teloxlife.com\n"
         "🌐 https://email.teloxlife.com\n"
         "📝 https://teloxlife.com/static/contact.html"),
        (["webmail", "email account", "email login"],
         "Access your webmail at https://email.teloxlife.com"),
        (["hi", "hello", "hey", "good morning", "good afternoon", "good evening"],
         "Hello! How can I help you today? Type /help to see what I can do."),
        (["thank", "thanks", "appreciate"],
         "You're welcome! Is there anything else I can help you with?")
    ]
    for keywords, response in faqs:
        if any(k in text for k in keywords):
            return response
    return None
