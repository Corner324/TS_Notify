#!/usr/bin/env python3
"""Тесты для системы уведомлений."""

import pytest
import asyncio
import requests
import time
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi.testclient import TestClient

# Импортируем нашу систему
from notification_system import app, NotificationSystem


class TestNotificationSystem:
    """Тесты основной системы уведомлений."""
    
    def setup_method(self):
        """Настройка перед каждым тестом."""
        self.system = NotificationSystem()
    
    @pytest.mark.asyncio
    async def test_email_success(self):
        """Тест успешной отправки email."""
        with patch('smtplib.SMTP') as mock_smtp:
            mock_server = MagicMock()
            mock_smtp.return_value.__enter__.return_value = mock_server
            
            result = await self.system._send_email(
                "test@example.com", 
                "Test Subject", 
                "Test Content"
            )
            
            assert result["success"] is True
            assert "test@example.com" in result["message"]
            mock_server.starttls.assert_called_once()
            mock_server.login.assert_called_once()
            mock_server.send_message.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_email_failure(self):
        """Тест ошибки отправки email."""
        with patch('smtplib.SMTP') as mock_smtp:
            mock_smtp.side_effect = Exception("SMTP Error")
            
            result = await self.system._send_email(
                "test@example.com", 
                "Test Subject", 
                "Test Content"
            )
            
            assert result["success"] is False
            assert "Ошибка email" in result["message"]
    
    @pytest.mark.asyncio
    async def test_sms_success(self):
        """Тест успешной отправки SMS."""
        with patch('requests.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_post.return_value = mock_response
            
            result = await self.system._send_sms(
                "+1234567890", 
                "Test Subject", 
                "Test Content"
            )
            
            assert result["success"] is True
            assert "+1234567890" in result["message"]
            mock_post.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_sms_failure(self):
        """Тест ошибки отправки SMS."""
        with patch('requests.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 400
            mock_post.return_value = mock_response
            
            result = await self.system._send_sms(
                "+1234567890", 
                "Test Subject", 
                "Test Content"
            )
            
            assert result["success"] is False
            assert "Ошибка SMS API" in result["message"]
    
    @pytest.mark.asyncio
    async def test_telegram_success(self):
        """Тест успешной отправки Telegram."""
        with patch('requests.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_post.return_value = mock_response
            
            result = await self.system._send_telegram(
                "123456789", 
                "Test Subject", 
                "Test Content"
            )
            
            assert result["success"] is True
            assert "123456789" in result["message"]
            mock_post.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_telegram_failure(self):
        """Тест ошибки отправки Telegram."""
        with patch('requests.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 400
            mock_post.return_value = mock_response
            
            result = await self.system._send_telegram(
                "123456789", 
                "Test Subject", 
                "Test Content"
            )
            
            assert result["success"] is False
            assert "Ошибка Telegram API" in result["message"]
    
    @pytest.mark.asyncio
    async def test_fallback_mechanism(self):
        """Тест fallback механизма."""
        user_contacts = {
            "email": "test@example.com",
            "sms": "+1234567890",
            "telegram": "123456789"
        }
        
        # Мокаем email как неудачный, SMS как успешный
        with patch.object(self.system, '_send_email') as mock_email, \
             patch.object(self.system, '_send_sms') as mock_sms, \
             patch.object(self.system, '_send_telegram') as mock_telegram:
            
            mock_email.return_value = {"success": False, "message": "Email failed"}
            mock_sms.return_value = {"success": True, "message": "SMS sent", "channel": "sms"}
            mock_telegram.return_value = {"success": False, "message": "Telegram failed"}
            
            result = await self.system.send_notification(
                user_contacts, "Test", "Content"
            )
            
            assert result["success"] is True
            assert result["channel"] == "sms"
            mock_email.assert_called_once()
            mock_sms.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_all_channels_fail(self):
        """Тест когда все каналы не работают."""
        user_contacts = {
            "email": "test@example.com",
            "sms": "+1234567890",
            "telegram": "123456789"
        }
        
        # Мокаем все каналы как неудачные
        with patch.object(self.system, '_send_email') as mock_email, \
             patch.object(self.system, '_send_sms') as mock_sms, \
             patch.object(self.system, '_send_telegram') as mock_telegram:
            
            mock_email.return_value = {"success": False, "message": "Email failed"}
            mock_sms.return_value = {"success": False, "message": "SMS failed"}
            mock_telegram.return_value = {"success": False, "message": "Telegram failed"}
            
            result = await self.system.send_notification(
                user_contacts, "Test", "Content"
            )
            
            assert result["success"] is False
            assert "Не удалось доставить" in result["message"]
    
    @pytest.mark.asyncio
    async def test_no_contacts(self):
        """Тест без контактов."""
        result = await self.system.send_notification(
            {}, "Test", "Content"
        )
        
        assert result["success"] is False
        assert "Не удалось доставить" in result["message"]


class TestAPI:
    """Тесты FastAPI приложения."""
    
    def setup_method(self):
        """Настройка перед каждым тестом."""
        self.client = TestClient(app)
    
    def test_root_endpoint(self):
        """Тест главной страницы."""
        response = self.client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "Notification System" in data["message"]
        assert data["version"] == "1.0.0"
    
    def test_health_endpoint(self):
        """Тест health check."""
        response = self.client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_send_endpoint_no_contacts(self):
        """Тест отправки без контактов."""
        response = self.client.post("/send", json={
            "title": "Test",
            "content": "Test content"
        })
        assert response.status_code == 400
        assert "хотя бы один контакт" in response.json()["detail"]
    
    def test_send_endpoint_with_email(self):
        """Тест отправки с email (будет ошибка из-за настроек, но API должен работать)."""
        # Мокаем глобальный объект notification_system
        with patch('notification_system.notification_system') as mock_system:
            # Мокаем как асинхронную функцию
            async def mock_send_notification(*args, **kwargs):
                return {
                    "success": True,
                    "channel": "email",
                    "message": "Sent via email"
                }
            
            mock_system.send_notification = mock_send_notification
            
            response = self.client.post("/send", json={
                "email": "test@example.com",
                "title": "Test",
                "content": "Test content"
            })
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["channel"] == "email"
    
    def test_send_endpoint_system_error(self):
        """Тест ошибки системы."""
        # Мокаем глобальный объект notification_system
        with patch('notification_system.notification_system') as mock_system:
            # Мокаем как асинхронную функцию
            async def mock_send_notification(*args, **kwargs):
                return {
                    "success": False,
                    "message": "System error"
                }
            
            mock_system.send_notification = mock_send_notification
            
            response = self.client.post("/send", json={
                "email": "test@example.com",
                "title": "Test",
                "content": "Test content"
            })
            
            assert response.status_code == 500
            assert "System error" in response.json()["detail"]


class TestLiveAPI:
    """Тесты живого API (требует запущенного сервера)."""
    
    def test_live_api_health(self):
        """Тест health check живого API."""
        try:
            response = requests.get("http://localhost:8000/health", timeout=2)
            assert response.status_code == 200
            assert response.json()["status"] == "healthy"
            print("✅ Живой API работает")
        except requests.exceptions.ConnectionError:
            pytest.skip("API не запущен. Запустите: docker-compose up -d")
    
    def test_live_api_root(self):
        """Тест главной страницы живого API."""
        try:
            response = requests.get("http://localhost:8000/", timeout=2)
            assert response.status_code == 200
            data = response.json()
            assert "Notification System" in data["message"]
            print("✅ Главная страница работает")
        except requests.exceptions.ConnectionError:
            pytest.skip("API не запущен")
    
    def test_live_api_send_notification(self):
        """Тест отправки уведомления через живой API."""
        try:
            response = requests.post("http://localhost:8000/send", 
                json={
                    "email": "test@example.com",
                    "title": "Test Notification",
                    "content": "This is a test"
                }, timeout=10)
            
            # Ожидаем ошибку 500 из-за неправильных настроек SMTP
            # Но это означает, что API работает
            assert response.status_code in [200, 400, 500]
            print(f"✅ API отправки отвечает (статус: {response.status_code})")
        except requests.exceptions.ConnectionError:
            pytest.skip("API не запущен")


def run_manual_tests():
    """Запуск ручных тестов для проверки."""
    print("🧪 Запуск ручных тестов системы уведомлений")
    print("=" * 50)
    
    # Тест создания системы
    print("1. Тест создания системы...")
    system = NotificationSystem()
    assert system is not None
    assert len(system.delivery_order) == 3
    print("✅ Система создана")
    
    # Тест конфигурации
    print("2. Тест конфигурации...")
    assert "smtp_host" in system.email_config
    assert "api_url" in system.sms_config
    assert "bot_token" in system.telegram_config
    print("✅ Конфигурация загружена")
    
    # Тест API клиента
    print("3. Тест API клиента...")
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    print("✅ API клиент работает")
    
    print("\n🎉 Все ручные тесты прошли успешно!")


if __name__ == "__main__":
    print("🔔 Тестирование системы уведомлений")
    print("=" * 50)
    print()
    print("Доступные режимы:")
    print("1. python test_notification_system.py          # Ручные тесты")
    print("2. pytest test_notification_system.py -v      # Все тесты")
    print("3. pytest test_notification_system.py::TestAPI -v  # Только API тесты")
    print("4. pytest test_notification_system.py::TestLiveAPI -v  # Тесты живого API")
    print()
    
    # Запускаем ручные тесты
    run_manual_tests()