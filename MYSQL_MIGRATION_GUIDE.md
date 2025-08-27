# MySQL Migration Guide: Adding join_token Column

This guide explains how to manually migrate your MySQL database to add the `join_token` column required for the new group functionality.

## Prerequisites

- Access to your MySQL database
- MySQL client (command line or GUI tool like phpMyAdmin)
- Backup of your database (recommended)

## Step 1: Backup Your Database

**IMPORTANT**: Always backup your database before making schema changes.

```bash
# Using mysqldump
mysqldump -u username -p database_name > backup_before_migration.sql

# Or if using a specific host/port
mysqldump -h hostname -P port -u username -p database_name > backup_before_migration.sql
```

## Step 2: Connect to Your Database

```bash
mysql -u username -p database_name
```

## Step 3: Check Current Schema

First, verify the current structure of your `group` table:

```sql
DESCRIBE `group`;
```

You should see something like:
```
+---------------+--------------+------+-----+-------------------+-------------------+
| Field         | Type         | Null | Key | Default          | Extra             |
+---------------+--------------+------+-----+-------------------+-------------------+
| id            | int          | NO   | PRI | NULL             | auto_increment    |
| group_link    | varchar(255) | NO   | UNI | NULL             |                   |
| title         | text         | NO   |     | NULL             |                   |
| admin_user_id | int          | NO   | MUL | NULL             |                   |
| created_at    | datetime     | YES  |     | NULL             |                   |
| updated_at    | datetime     | YES  |     | NULL             |                   |
+---------------+--------------+------+-----+-------------------+-------------------+
```

## Step 4: Add the join_token Column

Add the new column to your existing `group` table:

```sql
ALTER TABLE `group` ADD COLUMN join_token VARCHAR(255) NOT NULL;
```

## Step 5: Generate Unique Join Tokens

Now you need to generate unique join tokens for all existing groups. Here's how to do it:

### Option A: Generate Tokens Manually

For each existing group, you'll need to generate a unique 6-character alphanumeric token (A-Z, 0-9).

```sql
-- Example: Update existing groups with unique tokens
UPDATE `group` SET join_token = 'GLOBAL' WHERE group_link = 'global';
UPDATE `group` SET join_token = 'ABC123' WHERE group_link = 'my-group';
UPDATE `group` SET join_token = 'DEF456' WHERE group_link = 'another-group';
-- Continue for all your groups...
```

### Option B: Generate Tokens Using MySQL Functions

You can use MySQL to generate random tokens:

```sql
-- Create a function to generate random tokens
DELIMITER //
CREATE FUNCTION generate_token() RETURNS VARCHAR(6)
READS SQL DATA
DETERMINISTIC
BEGIN
    DECLARE token VARCHAR(6);
    DECLARE chars VARCHAR(36) DEFAULT 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
    DECLARE i INT DEFAULT 1;
    DECLARE rand_pos INT;

    SET token = '';
    WHILE i <= 6 DO
        SET rand_pos = FLOOR(1 + RAND() * 36);
        SET token = CONCAT(token, SUBSTRING(chars, rand_pos, 1));
        SET i = i + 1;
    END WHILE;

    RETURN token;
END //
DELIMITER ;

-- Update all groups with generated tokens
UPDATE `group` SET join_token = generate_token() WHERE join_token = '';

-- Drop the function after use
DROP FUNCTION generate_token;
```

**Note**: Option B may generate duplicate tokens. You'll need to check for duplicates and regenerate if necessary.

## Step 6: Check for Duplicate Tokens

Verify that all tokens are unique:

```sql
SELECT join_token, COUNT(*) as count, GROUP_CONCAT(group_link) as groups
FROM `group`
GROUP BY join_token
HAVING count > 1;
```

If you find duplicates, manually update them with unique tokens:

```sql
-- Example: Fix duplicate token
UPDATE `group` SET join_token = 'XYZ789' WHERE group_link = 'duplicate-group';
```

## Step 7: Add Unique Constraint

Once all tokens are unique, add the unique constraint:

```sql
ALTER TABLE `group` ADD UNIQUE KEY unique_join_token (join_token);
```

## Step 8: Verify the Migration

Check the final table structure:

```sql
DESCRIBE `group`;
```

You should now see:
```
+---------------+--------------+------+-----+-------------------+-------------------+
| Field         | Type         | Null | Key | Default          | Extra             |
+---------------+--------------+------+-----+-------------------+-------------------+
| id            | int          | NO   | PRI | NULL             | auto_increment    |
| group_link    | varchar(255) | NO   | UNI | NULL             |                   |
| title         | text         | NO   |     | NULL             |                   |
| admin_user_id | int          | NO   | MUL | NULL             |                   |
| join_token    | varchar(255) | NO   | UNI | NULL             |                   |
| created_at    | datetime     | YES  |     | NULL             |                   |
| updated_at    | datetime     | YES  |     | NULL             |                   |
+---------------+--------------+------+-----+-------------------+-------------------+
```

## Step 9: Test the Migration

Verify that your application can now work with the new schema:

```sql
-- Check that all groups have tokens
SELECT id, group_link, title, join_token FROM `group`;

-- Test the unique constraint
INSERT INTO `group` (group_link, title, admin_user_id, join_token, created_at, updated_at)
VALUES ('test-group', 'Test Group', 1, 'GLOBAL', NOW(), NOW());
-- This should fail because 'GLOBAL' already exists
```

## Complete Migration Script

Here's a complete migration script you can run:

```sql
-- MySQL Migration Script for join_token column
-- Run this in your MySQL database

-- 1. Add the column
ALTER TABLE `group` ADD COLUMN join_token VARCHAR(255) NOT NULL;

-- 2. Update existing groups with unique tokens
-- (Adjust these based on your actual groups)
UPDATE `group` SET join_token = 'GLOBAL' WHERE group_link = 'global';
UPDATE `group` SET join_token = 'ABC123' WHERE group_link = 'my-group';
UPDATE `group` SET join_token = 'DEF456' WHERE group_link = 'another-group';
-- Add more UPDATE statements for your groups...

-- 3. Add unique constraint
ALTER TABLE `group` ADD UNIQUE KEY unique_join_token (join_token);

-- 4. Verify the migration
SELECT id, group_link, title, join_token FROM `group`;
```

## Troubleshooting

### Common Issues

1. **Duplicate Token Error**
   ```sql
   -- Find duplicates
   SELECT join_token, COUNT(*) FROM `group` GROUP BY join_token HAVING COUNT(*) > 1;

   -- Fix duplicates manually
   UPDATE `group` SET join_token = 'NEW123' WHERE id = duplicate_group_id;
   ```

2. **Column Already Exists**
   ```sql
   -- Check if column exists
   SHOW COLUMNS FROM `group` LIKE 'join_token';

   -- If it exists, you can skip the ALTER TABLE step
   ```

3. **Foreign Key Constraints**
   ```sql
   -- Check for any foreign key issues
   SHOW CREATE TABLE `group`;
   ```

### Rollback Plan

If something goes wrong, you can rollback:

```sql
-- Remove the unique constraint
ALTER TABLE `group` DROP KEY unique_join_token;

-- Remove the column
ALTER TABLE `group` DROP COLUMN join_token;

-- Restore from backup if needed
-- mysql -u username -p database_name < backup_before_migration.sql
```

## Post-Migration Tasks

1. **Update Application**: Ensure your application code uses the new `join_token` field
2. **Test Functionality**: Verify that group joining works with tokens
3. **Update Documentation**: Update any internal documentation
4. **Monitor Logs**: Watch for any errors related to the new field

## Security Considerations

1. **Token Confidentiality**: Join tokens should be shared privately
2. **Token Rotation**: Consider changing tokens if they're compromised
3. **Access Control**: Ensure only authorized users can see group tokens

## Support

If you encounter issues during migration:
1. Check MySQL error logs
2. Verify database permissions
3. Ensure you have sufficient disk space
4. Test the migration on a copy of your database first

## Example Token Generation

Here are some example tokens you can use (make sure they're unique in your system):

- `GLOBAL` - Global group (reserved)
- `FAMILY` - Family group
- `WORK12` - Work team
- `FRIEND` - Friends group
- `SPORT1` - Sports team
- `MUSIC2` - Music group
- `TRAVEL` - Travel group
- `FOOD12` - Food lovers

Remember to replace these with your own unique tokens based on your actual groups.
