from dotenv import load_dotenv
load_dotenv()
import os, traceback
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

sg_key = os.getenv('SENDGRID_API_KEY')
sender  = os.getenv('SENDER_EMAIL')

print('Key:', sg_key[:15] + '...' if sg_key else 'NOT FOUND')
print('Sender:', sender)

try:
    message = Mail(
        from_email=(sender, 'CareerPulse Team'),
        to_emails=sender,
        subject='CareerPulse Test Email',
        html_content='<p>Test email working!</p>'
    )
    sg = SendGridAPIClient(sg_key)
    response = sg.send(message)
    print('Status code:', response.status_code)
    print('SUCCESS - check your inbox!')
except Exception as e:
    print('FAILED')
    traceback.print_exc()
