# Curry Leaf Kitchen | Full-Stack Restaurant Management Platform

A full-stack restaurant ordering and management platform designed to streamline online food ordering and restaurant operations through a responsive customer interface and an administrative dashboard.

## Overview

Curry Leaf Kitchen provides an integrated platform where customers can explore the menu, manage their shopping cart, place orders, and access their order history. Restaurant administrators can manage menu items, categories, and customer orders through dedicated management functionality.

The application follows a frontend–backend architecture, with RESTful APIs connecting the user interface to backend services and a PostgreSQL database.

## Core Features

**Customer Module**
- Secure user registration and authentication
- Dynamic food menu browsing
- Shopping cart and quantity management
- Order placement and order history
- Online payment integration support

**Administration Module**
- Centralized menu and category management
- Create, update, and delete food items
- Customer order management
- Order status updates

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, Vite, JavaScript |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| Authentication | JWT, Argon2 |
| API Architecture | RESTful APIs |
| Payment Integration | Razorpay |

## System Architecture

```text
Customer / Administrator
          |
          v
    React Frontend
          |
          v
     FastAPI Backend
          |
     +----+----+
     |         |
     v         v
PostgreSQL  Payment
 Database   Integration
```

## Project Structure

```text
CurryLeaf/
├── backend/          # API and server-side logic
├── frontend/         # React application
├── docs/             # Project documentation
├── docker-compose.yml
├── setup_local.py
├── .env.example
└── README.md
```

## Local Development

**Prerequisites**
- Python
- Node.js and npm
- PostgreSQL or Docker

**Setup**

```bash
git clone https://github.com/ramya24-may/food-ordering-website.git
cd food-ordering-website
```

Configure the required environment variables using `.env.example`, then follow the setup instructions in the `docs/` directory to start the frontend and backend services.

## Engineering Highlights

- Modular frontend and backend organization
- REST API-based client-server communication
- Relational database integration
- Secure password hashing and token-based authentication
- Environment-based configuration for sensitive credentials
- Containerized development support

## Future Scope

- Real-time order tracking and notifications
- Customer feedback and rating system
- Sales analytics and reporting dashboard
- Enhanced search and personalized recommendations

## Author

**Pinnamareddy Ramya Sri**  
B.Tech, Computer Science and Engineering

GitHub: [ramya24-may](https://github.com/ramya24-may)