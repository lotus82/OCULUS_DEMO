import smtplib
from smtplib import SMTP_SSL
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email import encoders
import ssl
from email.mime.text import MIMEText
from email.header import Header
from email.mime.image import MIMEImage
import os

class Email:

    # создание Singleton
    def __new__(cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super().__new__(cls)
        return Email.instance

    # инициализация
    def __init__(self, *args, **kwargs):
        self.base_folder = kwargs['base_folder']
        self.smtp_host = kwargs['host']
        self.login = kwargs['login']
        self.password = kwargs['password']
        self.recipients_emails = ''
        self.basename = 'logo.jpg'

    # отправка результата обследования на email
    def send_email(self, email_to, email_text, path, path_logo, ID=''):
        try:
            msg = MIMEMultipart('related')
            msg.attach(MIMEText(email_text, "plain", _charset="utf-8"))
            msg_content = '''
            <html><body><p><table><tr>
            <td><img src="cid:picture@example.com" width="300"></td>
            </tr></table></p></body></html>'''
            msg.attach(MIMEText((msg_content), 'html'))
            with open(path_logo, 'rb') as image_file:
                image = MIMEImage(image_file.read())
            image.add_header('Content-ID', '<picture@example.com>')
            image.add_header('Content-Disposition', 'inline', filename=self.basename)
            msg.attach(image)
            msg['Subject'] = Header('Результаты обследования', 'utf-8')
            msg['From'] = self.login
            msg['To'] = self.recipients_emails

            basename = "Video_" + ID + "_Pupil_Right.mp4"
            if (os.path.exists(os.path.join(path, basename))):
                part = MIMEBase('application', "octet-stream")
                part.set_payload(open(os.path.join(path, basename) ,"rb").read() )
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', 'attachment; filename="%s"' % basename)
                msg.attach(part)
            basename = "Video_" + ID + "_Pupil_Left.mp4"
            if (os.path.exists(os.path.join(path, basename))):
                part = MIMEBase('application', "octet-stream")
                part.set_payload(open(os.path.join(path, basename) ,"rb").read() )
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', 'attachment; filename="%s"' % basename)
                msg.attach(part)
            basename = "Video_" + ID + "_Pupil_Report.mp4"
            if (os.path.exists(os.path.join(path, basename))):
                part = MIMEBase('application', "octet-stream")
                part.set_payload(open(os.path.join(path, basename) ,"rb").read() )
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', 'attachment; filename="%s"' % basename)
                msg.attach(part)
            basename = "report_" + ID + ".png"
            if (os.path.exists(os.path.join(path, basename))):
                part = MIMEBase('application', "octet-stream")
                part.set_payload(open(os.path.join(path, basename) ,"rb").read() )
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', 'attachment; filename="%s"' % basename)
                msg.attach(part)

            smtp = smtplib.SMTP(self.smtp_host, 587, timeout=10)
            smtp.ehlo()
            smtp.starttls()
            smtp.login(self.login, self.password)
            try:
                s = smtp.sendmail(msg['From'], self.recipients_emails, msg.as_string())
                print(smtp.ehlo())
                return True
            finally:
                smtp.close()
        except Exception as err:
            print("[ERROR]: Ошибка отправки email" ,str(err))
            return False