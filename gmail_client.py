import imaplib
import email
from email.header import decode_header
import ssl
from typing import List, Dict, Optional
import logging
from datetime import datetime

class GmailClient:
    """Gmail IMAP client for fetching support emails"""
    
    def __init__(self, username: str, password: str, server: str = "imap.gmail.com"):
        self.username = username
        self.password = password
        self.server = server
        self.connection: Optional[imaplib.IMAP4_SSL] = None
        self.logger = logging.getLogger(__name__)
    
    def connect(self) -> bool:
        """Establish secure connection to Gmail IMAP server"""
        try:
            context = ssl.create_default_context()
            self.connection = imaplib.IMAP4_SSL(self.server, 993, ssl_context=context)
            self.connection.login(self.username, self.password)
            self.logger.info("Successfully connected to Gmail IMAP")
            return True
        except Exception as e:
            self.logger.error(f"Connection failed: {e}")
            return False
    
    def disconnect(self):
        """Close the IMAP connection"""
        if self.connection:
            try:
                self.connection.close()
                self.connection.logout()
                self.logger.info("Disconnected from Gmail IMAP")
            except Exception as e:
                self.logger.error(f"Error disconnecting: {e}")
    
    def fetch_support_emails(self, limit: int = 50) -> List[Dict]:
        """Fetch emails with support-related keywords"""
        if not self.connection:
            if not self.connect():
                return []
        
        try:
            self.connection.select("INBOX")
            
            # Search for support-related emails
            search_criteria = [
                'SUBJECT "Support"',
                'SUBJECT "Query"', 
                'SUBJECT "Request"',
                'SUBJECT "Help"',
                'SUBJECT "Issue"',
                'SUBJECT "Problem"'
            ]
            
            all_emails = []
            processed_ids = set()  # Avoid duplicates
            
            for criteria in search_criteria:
                try:
                    _, message_ids = self.connection.search(None, criteria)
                    if message_ids[0]:
                        for msg_id in message_ids[0].split()[:limit]:
                            if msg_id not in processed_ids:
                                email_data = self._parse_email(msg_id)
                                if email_data:
                                    all_emails.append(email_data)
                                    processed_ids.add(msg_id)
                except Exception as e:
                    self.logger.error(f"Error searching with criteria {criteria}: {e}")
                    continue
            
            # Sort by date (newest first)
            all_emails.sort(key=lambda x: x.get('timestamp', 0), reverse=True)
            return all_emails[:limit]
            
        except Exception as e:
            self.logger.error(f"Error fetching emails: {e}")
            return []
    
    def _parse_email(self, msg_id: bytes) -> Optional[Dict]:
        """Parse individual email message"""
        try:
            _, msg_data = self.connection.fetch(msg_id, "(RFC822)")
            email_message = email.message_from_bytes(msg_data[0][1])
            
            # Extract email components
            subject = self._decode_header(email_message.get("Subject", ""))
            sender = self._decode_header(email_message.get("From", ""))
            date_str = email_message.get("Date", "")
            body = self._extract_body(email_message)
            
            # Parse date
            try:
                date_parsed = email.utils.parsedate_to_datetime(date_str)
                timestamp = date_parsed.timestamp()
            except:
                timestamp = datetime.now().timestamp()
            
            return {
                "id": msg_id.decode(),
                "subject": subject,
                "sender": sender,
                "date": date_str,
                "timestamp": timestamp,
                "body": body,
                "raw_message": str(email_message)
            }
        except Exception as e:
            self.logger.error(f"Error parsing email {msg_id}: {e}")
            return None
    
    def _decode_header(self, header: str) -> str:
        """Decode email header"""
        if not header:
            return ""
        
        try:
            decoded_parts = decode_header(header)
            decoded_header = ""
            
            for part, encoding in decoded_parts:
                if isinstance(part, bytes):
                    if encoding:
                        part = part.decode(encoding)
                    else:
                        part = part.decode('utf-8', errors='ignore')
                decoded_header += part
            
            return decoded_header
        except Exception as e:
            self.logger.error(f"Error decoding header {header}: {e}")
            return str(header)
    
    def _extract_body(self, email_message) -> str:
        """Extract email body content"""
        body = ""
        
        try:
            if email_message.is_multipart():
                for part in email_message.walk():
                    content_type = part.get_content_type()
                    content_disposition = str(part.get("Content-Disposition", ""))
                    
                    # Skip attachments
                    if "attachment" in content_disposition:
                        continue
                    
                    if content_type == "text/plain":
                        try:
                            part_body = part.get_payload(decode=True)
                            if isinstance(part_body, bytes):
                                part_body = part_body.decode('utf-8', errors='ignore')
                            body += part_body
                        except:
                            continue
                    elif content_type == "text/html" and not body:
                        # Fallback to HTML if no plain text
                        try:
                            part_body = part.get_payload(decode=True)
                            if isinstance(part_body, bytes):
                                part_body = part_body.decode('utf-8', errors='ignore')
                            # Simple HTML tag removal
                            import re
                            body = re.sub(r'<[^>]+>', '', part_body)
                        except:
                            continue
            else:
                # Single part message
                content_type = email_message.get_content_type()
                if content_type == "text/plain":
                    body = email_message.get_payload(decode=True)
                    if isinstance(body, bytes):
                        body = body.decode('utf-8', errors='ignore')
                elif content_type == "text/html":
                    html_body = email_message.get_payload(decode=True)
                    if isinstance(html_body, bytes):
                        html_body = html_body.decode('utf-8', errors='ignore')
                    # Simple HTML tag removal
                    import re
                    body = re.sub(r'<[^>]+>', '', html_body)
        
        except Exception as e:
            self.logger.error(f"Error extracting email body: {e}")
        
        return body.strip()
    
    def mark_as_read(self, email_id: str):
        """Mark email as read"""
        try:
            if self.connection:
                self.connection.store(email_id, '+FLAGS', '\\Seen')
        except Exception as e:
            self.logger.error(f"Error marking email as read: {e}")
    
    def get_unread_count(self) -> int:
        """Get count of unread support emails"""
        try:
            if not self.connection:
                if not self.connect():
                    return 0
            
            self.connection.select("INBOX")
            _, messages = self.connection.search(None, 'UNSEEN')
            
            if messages[0]:
                return len(messages[0].split())
            return 0
        except Exception as e:
            self.logger.error(f"Error getting unread count: {e}")
            return 0