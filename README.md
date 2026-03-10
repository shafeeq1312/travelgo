# TravelGo - Real-Time Travel Booking Platform

A comprehensive travel booking system built with Flask and DynamoDB, supporting flights, hotels, trains, and buses.

## 🚀 Features

- **Multi-modal Travel Booking**: Book flights, hotels, trains, and buses
- **Real-time Availability**: Prevent overbooking with atomic seat/room management
- **User Management**: Registration, login, password reset
- **Booking Management**: View history, cancel bookings, download invoices
- **Seat Selection**: Interactive seat picker for flights, trains, and buses
- **QR Code Tickets**: Generate and verify digital tickets
- **Email Notifications**: Booking confirmations and cancellation emails
- **Price Comparison**: Compare prices across different travel modes

## 🛠️ Tech Stack

- **Backend**: Flask 2.3.3
- **Database**: AWS DynamoDB (with local development support)
- **PDF Generation**: ReportLab
- **Authentication**: bcrypt password hashing
- **Email**: Flask-Mail with Gmail SMTP
- **QR Codes**: qrcode library

## 📋 Prerequisites

- Python 3.9+
- Java 17+ (for DynamoDB Local)
- AWS Account (for production deployment)

## 🔧 Installation

### 1. Clone the repository

```bash
git clone https://github.com/shafeeq1312/AWS-.git
cd AWS-
```

### 2. Create virtual environment

```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
```

### 3. Install dependencies

```bash
cd travelgo/backend
pip install -r requirements.txt
```

### 4. Configure environment

Copy `.env.example` to `.env` and update values:

```bash
cp .env.example .env
```

**For Local Development:**
```env
AWS_REGION=ap-south-1
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
DYNAMODB_ENDPOINT_URL=http://[::1]:8000
DYNAMODB_TABLE_PREFIX=travelgo_
```

**For AWS Production:**
```env
AWS_REGION=ap-south-1
AWS_ACCESS_KEY_ID=your-access-key-id
AWS_SECRET_ACCESS_KEY=your-secret-access-key
DYNAMODB_ENDPOINT_URL=
DYNAMODB_TABLE_PREFIX=travelgo_
```

## 🚀 Running Locally

### Start DynamoDB Local

```bash
cd tools/dynamodb-local
java -D"java.library.path=./DynamoDBLocal_lib" -jar DynamoDBLocal.jar -sharedDb -port 8000
```

### Start Flask Application

```bash
cd travelgo/backend
python app.py
```

Access the application at: `http://127.0.0.1:5000`

## ☁️ AWS Deployment

### Required IAM Permissions

Create an IAM user/role with the following DynamoDB permissions:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:CreateTable",
        "dynamodb:DescribeTable",
        "dynamodb:PutItem",
        "dynamodb:GetItem",
        "dynamodb:UpdateItem",
        "dynamodb:DeleteItem",
        "dynamodb:Scan"
      ],
      "Resource": "arn:aws:dynamodb:ap-south-1:*:table/travelgo_*"
    }
  ]
}
```

### Deployment Steps

1. Set AWS credentials in `.env`
2. Remove `DYNAMODB_ENDPOINT_URL` (or set it empty)
3. Deploy to EC2, Elastic Beanstalk, or ECS
4. Run with production server:

```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## 📁 Project Structure

```
travelgo/backend/
├── app.py                      # Main application factory
├── config.py                   # Configuration settings
├── requirements.txt            # Python dependencies
├── models/                     # DynamoDB data models
│   ├── booking_model.py
│   ├── flight_model.py
│   ├── hotel_model.py
│   ├── train_model.py
│   ├── bus_model.py
│   ├── user_model.py
│   └── dynamodb_base.py       # Base model utilities
├── routes/                     # Flask blueprints
│   ├── auth_routes.py
│   ├── booking_routes.py
│   ├── flight_routes.py
│   ├── hotel_routes.py
│   ├── train_routes.py
│   └── bus_routes.py
├── services/                   # Business logic
│   ├── dynamodb_service.py
│   ├── email_service.py
│   ├── invoice_service.py
│   ├── notification_service.py
│   ├── search_service.py
│   └── ticket_service.py
├── templates/                  # HTML templates
└── static/                     # CSS, JS, images
```

## 🔒 Security Notes

- Never commit `.env` files to git
- Use app passwords for Gmail SMTP
- Rotate AWS keys if accidentally exposed
- Use IAM roles in production instead of access keys
- Enable HTTPS in production

## 📝 Database Migration

This project was migrated from MongoDB to DynamoDB. Key changes:
- Replaced `pymongo` with `boto3`
- Implemented DynamoDB-compatible data models
- Added local development fallback to DynamoDB Local
- Legacy `_id` compatibility maintained for backward compatibility

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📄 License

This project is for educational purposes.

## 👥 Author

Shafeeq - [GitHub](https://github.com/shafeeq1312)
# travelgo
