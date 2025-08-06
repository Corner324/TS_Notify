#!/usr/bin/env python3
"""
Система уведомлений с fallback механизмом.

Поддерживает отправку уведомлений через:
- Email (SMTP)
- SMS (HTTP API)
- Telegram (Bot API)

Если один способ не работает, автоматически пробует следующий.
"""

import smtplib
import requests
import logging
from email.mime.text import MIMEText
from typing import Dict, List
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import uvicorn


# Pydantic модель для запроса
class NotificationRequest(BaseModel):
    email: Optional[str] = None
    phone: Optional[str] = None
    telegram: Optional[str] = None
    title: str = "Уведомление"
    content: str = "Содержимое уведомления"


# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NotificationSystem:
    """Система уведомлений с fallback."""
    
    def __init__(self):
        """Инициализация системы."""
        # Конфигурация провайдеров (заменить на реальные данные)
        self.email_config = {
            "smtp_host": "smtp.gmail.com",
            "smtp_port": 587,
            "username": "your_email@gmail.com",
            "password": "your_password"
        }
        
        self.sms_config = {
            "api_url": "https://api.sms-service.com/send",
            "api_key": "your_sms_api_key"
        }
        
        self.telegram_config = {
            "bot_token": "your_telegram_bot_token"
        }
        
        # Порядок попыток доставки
        self.delivery_order = ["email", "sms", "telegram"]
    
    async def send_notification(
        self,
        user_contacts: Dict[str, str],
        title: str,
        content: str
    ) -> Dict[str, any]:
        """
        Отправить уведомление с fallback механизмом.
        
        Args:
            user_contacts: {"email": "...", "phone": "...", "telegram": "..."}
            title: Заголовок уведомления
            content: Содержимое уведомления
            
        Returns:
            Результат отправки
        """
        logger.info(f"Отправка уведомления: {title}")
        
        # Пробуем каждый канал по порядку
        for channel in self.delivery_order:
            try:
                # Проверяем наличие контакта (поддерживаем и phone, и sms)
                contact = user_contacts.get(channel)
                if not contact and channel == "sms":
                    contact = user_contacts.get("phone")
                if not contact:
                    logger.warning(f"Нет контакта для {channel}")
                    continue
                
                # Отправляем через соответствующий канал
                if channel == "email":
                    result = await self._send_email(contact, title, content)
                elif channel == "sms":
                    result = await self._send_sms(contact, title, content)
                elif channel == "telegram":
                    result = await self._send_telegram(contact, title, content)
                else:
                    continue
                
                # Если успешно - возвращаем результат
                if result["success"]:
                    logger.info(f"✅ Успешно отправлено через {channel}")
                    return {
                        "success": True,
                        "channel": channel,
                        "message": f"Доставлено через {channel}"
                    }
                else:
                    logger.warning(f"❌ Не удалось отправить через {channel}: {result['message']}")
                    
            except Exception as e:
                logger.error(f"❌ Ошибка при отправке через {channel}: {e}")
                continue
        
        # Если все каналы не сработали
        logger.error("❌ Не удалось доставить уведомление ни через один канал")
        return {
            "success": False,
            "message": "Не удалось доставить уведомление"
        }
    
    async def _send_email(self, recipient: str, title: str, content: str) -> Dict[str, any]:
        """Отправить email."""
        try:
            message = MIMEText(content, "plain", "utf-8")
            message["Subject"] = title
            message["From"] = self.email_config["username"]
            message["To"] = recipient
            
            with smtplib.SMTP(self.email_config["smtp_host"], self.email_config["smtp_port"]) as server:
                server.starttls()
                server.login(self.email_config["username"], self.email_config["password"])
                server.send_message(message)
            
            return {"success": True, "message": f"Email отправлен на {recipient}"}
            
        except Exception as e:
            return {"success": False, "message": f"Ошибка email: {str(e)}"}
    
    async def _send_sms(self, recipient: str, title: str, content: str) -> Dict[str, any]:
        """Отправить SMS."""
        try:
            sms_text = f"{title}: {content}"
            payload = {
                "to": recipient,
                "text": sms_text,
                "api_key": self.sms_config["api_key"]
            }
            
            response = requests.post(self.sms_config["api_url"], json=payload, timeout=10)
            
            if response.status_code == 200:
                return {"success": True, "message": f"SMS отправлена на {recipient}"}
            else:
                return {"success": False, "message": f"Ошибка SMS API: {response.status_code}"}
                
        except Exception as e:
            return {"success": False, "message": f"Ошибка SMS: {str(e)}"}
    
    async def _send_telegram(self, recipient: str, title: str, content: str) -> Dict[str, any]:
        """Отправить Telegram сообщение."""
        try:
            api_url = f"https://api.telegram.org/bot{self.telegram_config['bot_token']}/sendMessage"
            message_text = f"*{title}*\n\n{content}"
            
            payload = {
                "chat_id": recipient,
                "text": message_text,
                "parse_mode": "Markdown"
            }
            
            response = requests.post(api_url, json=payload, timeout=10)
            
            if response.status_code == 200:
                return {"success": True, "message": f"Telegram отправлено в чат {recipient}"}
            else:
                return {"success": False, "message": f"Ошибка Telegram API: {response.status_code}"}
                
        except Exception as e:
            return {"success": False, "message": f"Ошибка Telegram: {str(e)}"}


# Создаем FastAPI приложение
app = FastAPI(
    title="Notification System",
    description="Система уведомлений с fallback механизмом",
    version="1.0.0"
)

# Создаем экземпляр системы уведомлений
notification_system = NotificationSystem()


@app.get("/")
async def root():
    """Главная страница."""
    return {
        "message": "Notification System",
        "description": "Система уведомлений с поддержкой Email, SMS, Telegram",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """Проверка здоровья системы."""
    return {"status": "healthy", "message": "Система работает"}


@app.post("/send")
async def send_notification(request: NotificationRequest):
    """
    Отправить уведомление пользователю.
    
    Примеры использования:
    
    POST /send
    {
        "email": "user@example.com",
        "phone": "+1234567890", 
        "telegram": "123456789",
        "title": "Важное уведомление",
        "content": "Это тестовое уведомление"
    }
    """
    # Собираем контакты пользователя
    user_contacts = {}
    if request.email:
        user_contacts["email"] = request.email
    if request.phone:
        user_contacts["phone"] = request.phone
    if request.telegram:
        user_contacts["telegram"] = request.telegram
    
    # Проверяем, что есть хотя бы один контакт
    if not user_contacts:
        raise HTTPException(
            status_code=400,
            detail="Необходимо указать хотя бы один контакт (email, phone или telegram)"
        )
    
    try:
        # Отправляем уведомление
        result = await notification_system.send_notification(
            user_contacts=user_contacts,
            title=request.title,
            content=request.content
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": result["message"],
                "channel": result.get("channel"),
                "contacts_tried": list(user_contacts.keys())
            }
        else:
            raise HTTPException(
                status_code=500,
                detail=result["message"]
            )
            
    except Exception as e:
        logger.exception(f"Ошибка отправки уведомления: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка отправки: {str(e)}"
        )


if __name__ == "__main__":
    print("Запуск системы уведомлений...")
    print("API будет доступен на: http://localhost:8000")
    print("Документация: http://localhost:8000/docs")
    print()
    print("Пример использования:")
    print("curl -X POST 'http://localhost:8000/send' \\")
    print("  -H 'Content-Type: application/json' \\")
    print("  -d '{")
    print('    "email": "user@example.com",')
    print('    "phone": "+1234567890",')
    print('    "telegram": "123456789",')
    print('    "title": "Тест",')
    print('    "content": "Тестовое уведомление"')
    print("  }'")
    print()
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )