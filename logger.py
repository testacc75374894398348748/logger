"""
IP Logger - Сервис для сбора IP-адресов пользователей
Запуск: python ip_logger.py
Доступ: http://localhost:8000 (для получения данных)
API: http://localhost:8001/api/...

Как получить данные пользователя, перешедшего по ссылке:
1. Создайте ссылку: http://localhost:8000
2. Отправьте её пользователю (через email, SMS, мессенджер)
3. Когда пользователь перейдет по ссылке, он получит JSON с его данными
4. Данные сохраняются в ip_logs.json

Примеры использования:
- http://localhost:8000 - получает данные текущего пользователя
- http://localhost:8001/api/last-log - последний лог
- http://localhost:8001/api/stats - статистика
"""

import json
import os
from datetime import datetime
import socketserver
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler


# Хранилище логов
LOGS_FILE = 'ip_logs.json'
logs = []


def save_log(log_data):
    """Сохранить лог в файл"""
    with open(LOGS_FILE, 'r+') as f:
        logs.append(log_data)
        f.seek(0)
        json.dump(logs, f, indent=2)


class IPLoggerHandler(socketserver.ThreadingMixIn, socketserver.TCPServer):
    """Обработчик запросов для сбора IP-адресов"""
    allow_reuse_address = True
    
    def handle(self):
        try:
            # Получаем IP-адрес клиента
            ip = self.client_address[0]
            
            # Получаем информацию о пользователе
            user_info = {
                'ip_address': ip,
                'timestamp': datetime.utcnow().isoformat() + 'Z',
                'user_agent': '',  # В http.server сложно получить User-Agent напрямую
                'referer': '',
                'client_name': self.client_address[1],
            }
            
            save_log(user_info)
        except Exception as e:
            print(f"Error handling request: {e}")


def get_last_log():
    """Получить последний сохраненный лог"""
    if not logs:
        return None
    
    last_log = logs[-1]
    
    return {
        'status': 'success',
        **last_log
    }


def get_stats():
    """Получить статистику по запросам"""
    total_logs = len(logs)
    unique_ips = set()
    
    for log in logs:
        if 'ip_address' in log:
            unique_ips.add(log['ip_address'])
    
    return {
        'status': 'success',
        'total_requests': total_logs,
        'unique_ips': len(unique_ips),
        'logs_count': total_logs
    }


def get_all_logs():
    """Получить все сохраненные логи"""
    return {
        'status': 'success',
        'count': len(logs),
        'logs': logs
    }


# Запуск сервера в отдельном потоке
server = IPLoggerHandler(('0.0.0.0', 8000), '')

class IPLoggerHTTPHandler(BaseHTTPRequestHandler):
    """Обработчик HTTP запросов для получения данных"""
    
    def do_GET(self):
        # Получаем информацию о пользователе
        user_info = {
            'ip_address': self.client_address[0],
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'user_agent': self.headers.get('User-Agent'),
            'referer': self.headers.get('Referer'),
            'client_name': self.client_address[1],
        }
        
        save_log(user_info)
        
        # Отправляем ответ
        response = {
            'status': 'success',
            **user_info
        }
        
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(response).encode())
    
    def log_message(self, format, *args):
        # Отключаем стандартные логи сервера
        pass

# Запускаем HTTP сервер для получения данных
http_server = HTTPServer(('0.0.0.0', 8001), IPLoggerHTTPHandler)

# Запускаем HTTP сервер в отдельном потоке
thread2 = threading.Thread(target=http_server.serve_forever, daemon=True)
thread2.start()


if __name__ == '__main__':
    # Создаем файл логов если не существует
    if not os.path.exists(LOGS_FILE):
        with open(LOGS_FILE, 'w') as f:
            json.dump([], f)
    
    print("IP Logger запущен на http://0.0.0.0:8000")
    print("API доступен на http://localhost:8001")
    print("Нажмите Ctrl+C для остановки...")
