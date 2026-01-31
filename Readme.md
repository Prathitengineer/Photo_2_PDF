Photo to PDF Converter
A powerful Django web application that converts multiple images to high-quality PDF files with customizable sequencing and automatic cleanup.

https://img.shields.io/badge/Django-5.2-green
https://img.shields.io/badge/Python-3.8%252B-blue
https://img.shields.io/badge/License-MIT-yellow

🌟 Features
🔄 Core Functionality
Multiple Image Upload: Upload multiple photos at once with drag & drop support

Custom Sequencing: Drag and drop interface to rearrange photo order

High-Quality PDF Export: Convert images to PDF without quality loss

Custom PDF Names: Users can specify their preferred PDF filename

Automatic Cleanup: All uploaded files are automatically deleted when sessions end

👥 User Management
Guest Accounts: Quick access without registration (5-digit guest IDs)

User Registration: Persistent accounts for regular users

Session Management: Automatic cleanup of temporary files

Secure Authentication: Simplified login/signup process

🛡️ Privacy & Security
Automatic File Cleanup: All uploaded images are deleted after:

Browser closure

Session expiration (5 minutes for guests)

User logout

PDF download completion

User Isolation: Each user's files are stored in separate directories

No Data Persistence: Temporary storage only during active sessions