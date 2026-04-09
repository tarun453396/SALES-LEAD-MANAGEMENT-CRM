# SalesFlow Database Schema

This document details the SQLite/SQLAlchemy schema used in the CRM.

## Tables

### `users`
- **id**: Integer, Primary Key
- **email**: String, Unique, Indexed
- **hashed_password**: String
- **full_name**: String
- **role**: String (Admin, Manager, Sales Rep)
- **is_active**: Integer (0/1)

### `leads`
- **id**: Integer, Primary Key
- **name**: String, Indexed
- **company**: String
- **email**: String, Unique, Indexed
- **phone**: String
- **source**: String (Organic, Paid, Referral)
- **industry**: String
- **status**: String (New, Contacted, Qualified, Proposal, Negotiation, Won, Lost)
- **lead_score**: Float (Calculated)
- **created_at**: DateTime

### `interactions`
- **id**: Integer, Primary Key
- **lead_id**: Integer, Foreign Key -> `leads.id`
- **type**: String (Email, Call, Meeting)
- **notes**: Text
- **created_at**: DateTime

## Relationships
- A `lead` can have many `interactions`.
