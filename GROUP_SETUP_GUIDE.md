# Group Setup Guide

This guide explains how to manually create and manage groups in the People Circles application. Groups are now created manually in the database rather than through the bot interface.

## Overview

Groups in People Circles allow users to share location points with other members. Each group has:
- A unique `group_link` (internal identifier)
- A `title` (display name)
- An `admin_user_id` (user who manages the group)
- A `join_token` (6-character code for users to join)

## Database Schema

The `group` table structure:
```sql
CREATE TABLE "group" (
    id INTEGER NOT NULL,
    group_link VARCHAR(255) NOT NULL UNIQUE,
    title TEXT NOT NULL,
    admin_user_id INTEGER NOT NULL,
    join_token VARCHAR(255) NOT NULL UNIQUE,
    created_at DATETIME,
    updated_at DATETIME,
    PRIMARY KEY (id),
    FOREIGN KEY(admin_user_id) REFERENCES user (id)
);
```

## Manual Group Creation

### 1. SQLite Database

```sql
-- Insert a new group
INSERT INTO "group" (group_link, title, admin_user_id, join_token, created_at, updated_at)
VALUES ('my-group', 'My Awesome Group', 1, 'ABC123', datetime('now'), datetime('now'));

-- Insert user-group relationship
INSERT INTO user_group (group_id, user_id, created_at)
VALUES (1, 1, datetime('now'));
```

### 2. MySQL Database

```sql
-- Insert a new group
INSERT INTO `group` (group_link, title, admin_user_id, join_token, created_at, updated_at)
VALUES ('my-group', 'My Awesome Group', 1, 'ABC123', NOW(), NOW());

-- Insert user-group relationship
INSERT INTO user_group (group_id, user_id, created_at)
VALUES (1, 1, NOW());
```

## Group Types

### Global Group
The global group is automatically created and all users are added to it by default.

```sql
-- Global group (created automatically)
INSERT INTO "group" (group_link, title, admin_user_id, join_token, created_at, updated_at)
VALUES ('global', 'Global', 1, 'GLOBAL', datetime('now'), datetime('now'));
```

### Custom Groups
Custom groups can be created for specific purposes (e.g., family, friends, work team).

```sql
-- Example: Family group
INSERT INTO "group" (group_link, title, admin_user_id, join_token, created_at, updated_at)
VALUES ('family', 'Family', 1, 'FAMILY', datetime('now'), datetime('now'));

-- Example: Work team
INSERT INTO "group" (group_link, title, admin_user_id, join_token, created_at, updated_at)
VALUES ('work-team', 'Work Team', 2, 'WORK12', datetime('now'), datetime('now'));
```

## Join Token Generation

Join tokens are 6-character alphanumeric codes (A-Z, 0-9). They must be unique across all groups.

### Token Examples
- `ABC123` - Family group
- `WORK12` - Work team
- `FRIEND` - Friends group
- `GLOBAL` - Global group (reserved)

### Token Requirements
- Exactly 6 characters
- Uppercase letters and numbers only
- Must be unique across all groups
- Should be memorable for users

## User Management

### Adding Users to Groups

```sql
-- Add user to group
INSERT INTO user_group (group_id, user_id, created_at)
VALUES (1, 2, datetime('now'));
```

### Removing Users from Groups

```sql
-- Remove user from group
DELETE FROM user_group
WHERE group_id = 1 AND user_id = 2;
```

### Checking Group Membership

```sql
-- Check if user is in group
SELECT COUNT(*) FROM user_group
WHERE group_id = 1 AND user_id = 2;

-- List all users in a group
SELECT u.first_name, u.username, u.telegram_id
FROM user u
JOIN user_group ug ON u.id = ug.user_id
WHERE ug.group_id = 1;
```

## Privacy and Access Control

### Location Visibility
Users can only see location points from other users who are in the same groups:
- Global group members see all global group locations
- Custom group members see locations from users in their groups
- Users not in any groups see only their own locations

### API Endpoint
The `/api/all-map-data` endpoint now supports privacy control:
```
GET /api/all-map-data?requesting_user_id=123456789
```

This ensures users only see locations from users in their groups.

## Complete Example

Here's a complete example of creating a family group:

```sql
-- 1. Create the group
INSERT INTO "group" (group_link, title, admin_user_id, join_token, created_at, updated_at)
VALUES ('family', 'Family Group', 1, 'FAMILY', datetime('now'), datetime('now'));

-- 2. Add admin user to the group
INSERT INTO user_group (group_id, user_id, created_at)
VALUES (LAST_INSERT_ROWID(), 1, datetime('now'));

-- 3. Add other family members
INSERT INTO user_group (group_id, user_id, created_at)
VALUES (LAST_INSERT_ROWID(), 2, datetime('now'));

INSERT INTO user_group (group_id, user_id, created_at)
VALUES (LAST_INSERT_ROWID(), 3, datetime('now'));
```

## Migration from Old System

If you have an existing database without the `join_token` column, you need to migrate it manually:

### For MySQL Databases
See the [MySQL Migration Guide](MYSQL_MIGRATION_GUIDE.md) for detailed step-by-step instructions.

### For SQLite Databases
You can use the built-in migration functionality in the application, or manually add the column:

```sql
-- Add the join_token column
ALTER TABLE "group" ADD COLUMN join_token VARCHAR(255) NOT NULL;

-- Update existing groups with unique tokens
UPDATE "group" SET join_token = 'GLOBAL' WHERE group_link = 'global';
-- Add more UPDATE statements for your groups...

-- Make it unique (SQLite doesn't support adding unique constraints to existing tables)
-- You may need to recreate the table with the constraint
```

## Best Practices

1. **Token Management**: Keep a secure list of join tokens
2. **Group Naming**: Use descriptive but concise group names
3. **Admin Rights**: Only give admin rights to trusted users
4. **Token Sharing**: Share tokens securely with intended members
5. **Regular Review**: Periodically review group memberships

## Troubleshooting

### Common Issues

1. **Duplicate Token Error**: Ensure all join tokens are unique
2. **Foreign Key Error**: Verify admin_user_id exists in the user table
3. **Unique Constraint Error**: Check that group_link and join_token are unique

### Verification Queries

```sql
-- Check all groups
SELECT * FROM "group";

-- Check group memberships
SELECT g.title, u.first_name, u.telegram_id
FROM "group" g
JOIN user_group ug ON g.id = ug.group_id
JOIN user u ON ug.user_id = u.id
ORDER BY g.title, u.first_name;

-- Check for duplicate tokens
SELECT join_token, COUNT(*) as count
FROM "group"
GROUP BY join_token
HAVING count > 1;
```

## Security Considerations

1. **Token Confidentiality**: Join tokens should be shared privately
2. **Admin Access**: Limit admin access to necessary users only
3. **Regular Audits**: Review group memberships regularly
4. **Token Rotation**: Consider changing tokens if compromised

## Support

For additional help with group setup, check:
- Database logs for error messages
- Application logs for API issues
- User feedback for usability problems
