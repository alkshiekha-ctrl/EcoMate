/*
This schema creates 4 tables: users with their hashed passwords, authentication tokens which
stores each user's bearer token, the food items each user tracks, and
a shared table of bin guidance.
*/
CREATE TABLE users (
  user_id INT AUTO_INCREMENT PRIMARY KEY,
  email VARCHAR(255) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL
);

CREATE TABLE auth_tokens (
  token_hash CHAR(64) PRIMARY KEY,
  user_id INT NOT NULL,
  expires_at DATETIME NOT NULL,
  FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE items (
  item_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  name VARCHAR(255) NOT NULL,
  quantity INT NOT NULL DEFAULT 1,
  expiry_date DATE NOT NULL,
  expiry_type ENUM('best_before', 'use_by') NOT NULL,
  status ENUM('active', 'eaten', 'wasted') NOT NULL DEFAULT 'active',
  FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE bin_rules (
  bin_rule_id INT AUTO_INCREMENT PRIMARY KEY,
  item_name VARCHAR(100) NOT NULL,
  bin_type VARCHAR(50) NOT NULL,
  notes VARCHAR(255) NOT NULL
);
  
