HOW TO RUN
1. pip install -r requirements.txt
2. python backend/app.py
3. Open http://127.0.0.1:5000  (do not double-click index.html)

LOGIN
Create an account with an email or phone number and a password (8+ characters).
Accounts are saved in backend/users.db. Do not share users.db, users.xlsx, secret.key or otp_settings.ini.
Wrong details show "Invalid email or password."

FORGOT PASSWORD (OTP)
Click "Forgot password?" and enter your email or phone number.
Real emails and SMS need your own keys in backend/otp_settings.ini:
  Email: a Gmail address and a Google "App password" (needs 2-Step Verification
         on that Google account). The normal Gmail password will not work.
  SMS:   a Fast2SMS API key (https://www.fast2sms.com). Indian mobile numbers only.
         SMS is charged by Fast2SMS.
While these are blank the site runs in demo mode: the OTP is printed in the
window where app.py is running. Restart app.py after editing the file.

USER DATA IN EXCEL
Open backend/users.xlsx. It updates on sign up, log in and password reset.
Passwords are never written to it. It is a copy to read: changes made in Excel
do not change accounts. Close it in Excel to let it update
(or run: python backend/excel.py).

STRUCTURE
backend/database.py   SQLite database (users.db) and member count
backend/auth.py       Sign up, log in, forgot password, log out
backend/otp.py        Makes, sends and checks OTP codes
backend/excel.py      Writes users.xlsx
frontend/login.html   Login and sign-up page (with login.js)
backend/app.py        Python (Flask) API: /api/roles, /api/analyze and /api/members
backend/analyzer.py   Scoring and matching rules
frontend/index.html   Page layout
frontend/style.css    Design and animations
frontend/builder.html Create a resume and save it as PDF (with builder.js)
frontend/app.js       Sends the resume to the API and shows the results
frontend/effects.js   3D network and card tilt

debug=True is for your own computer only. Turn it off before putting the site online.
