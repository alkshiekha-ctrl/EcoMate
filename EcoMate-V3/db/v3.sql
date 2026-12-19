-- Apply once after schema.sql and teams.sql; back up existing database first.
ALTER TABLE items ADD COLUMN category VARCHAR(40) NOT NULL DEFAULT 'Other', ADD COLUMN reminder BOOLEAN NOT NULL DEFAULT TRUE;
CREATE TABLE item_suggestions (suggestion_id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, name VARCHAR(100) NOT NULL, FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE);
