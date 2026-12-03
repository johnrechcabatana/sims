# SIMS — Supply Inventory Management System

Initial local deployment for Supply Group, Logistics Support Command, AFP.

## Roles (created on install/migrate)
- SIMS Client
- Supply Group Operator
- Commander User
- SIMS Admin

## Flow
Client cart checkout → Material Request (unified serial) → print Requisition Attachment / RIS / ITR / PTR
→ Supply Group verifies offline authorization → Stock Entry Material Issue → Tally-Out → stock deducted.

## Setup
```bash
cd /home/frappe/frappe-bench
bench --site site1.local migrate
```
