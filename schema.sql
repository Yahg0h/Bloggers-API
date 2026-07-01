-- ==========================================
-- BloggersAPI Database Schema v1.0.0
-- MySQL 8.0+
-- ==========================================
 
-- Drop tables if they exist (development convenience)
DROP TABLE IF EXISTS comments;
DROP TABLE IF EXISTS posts;
DROP TABLE IF EXISTS users;
 
-- ==========================================
-- USERS TABLE
-- Stores user credentials and role information
-- ==========================================
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT 'Unique user identifier',
    username VARCHAR(50) NOT NULL UNIQUE COMMENT 'Unique username for login (3-50 chars)',
    email VARCHAR(255) NOT NULL UNIQUE COMMENT 'Unique email address',
    password_hash VARCHAR(255) NOT NULL COMMENT 'Hashed password using Werkzeug',
    is_admin BOOLEAN NOT NULL DEFAULT FALSE COMMENT 'Admin role flag (0=regular user, 1=admin)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Account creation timestamp',
    
    -- Indices for faster lookups
    INDEX idx_username (username),
    INDEX idx_email (email),
    INDEX idx_is_admin (is_admin),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='User accounts and authentication data';
 
-- ==========================================
-- POSTS TABLE
-- Stores blog posts linked to their authors
-- ==========================================
CREATE TABLE posts (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT 'Unique post identifier',
    title VARCHAR(255) NOT NULL COMMENT 'Post title (max 255 chars)',
    content LONGTEXT NOT NULL COMMENT 'Full post content (supports large text)',
    author_id INT NOT NULL COMMENT 'Foreign key to users table',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Post creation timestamp',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Last update timestamp (auto-updates on modification)',
    
    -- Foreign key constraint with cascade delete
    CONSTRAINT fk_posts_author FOREIGN KEY (author_id) 
        REFERENCES users(id) ON DELETE CASCADE COMMENT 'Deleting a user removes all their posts',
    
    -- Indices for faster queries
    INDEX idx_author_id (author_id),
    INDEX idx_created_at (created_at),
    INDEX idx_updated_at (updated_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Blog posts created by users';
 
-- ==========================================
-- COMMENTS TABLE
-- Stores comments on posts linked to users
-- ==========================================
CREATE TABLE comments (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT 'Unique comment identifier',
    post_id INT NOT NULL COMMENT 'Foreign key to posts table',
    author_id INT NOT NULL COMMENT 'Foreign key to users table',
    content LONGTEXT NOT NULL COMMENT 'Comment text (supports large text)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Comment creation timestamp',
    
    -- Foreign key constraints with cascade delete
    CONSTRAINT fk_comments_post FOREIGN KEY (post_id) 
        REFERENCES posts(id) ON DELETE CASCADE COMMENT 'Deleting a post removes all its comments',
    CONSTRAINT fk_comments_author FOREIGN KEY (author_id) 
        REFERENCES users(id) ON DELETE CASCADE COMMENT 'Deleting a user removes all their comments',
    
    -- Indices for faster queries
    INDEX idx_post_id (post_id),
    INDEX idx_author_id (author_id),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Comments on blog posts';
 
-- ==========================================
-- SCHEMA VERSION & NOTES
-- ==========================================
-- Version: 1.0.0
-- Created: 2026-06-30
-- 
-- Features:
-- - UTF8MB4 encoding for full Unicode support (emojis, special chars)
-- - InnoDB engine for transactions and foreign key constraints
-- - Cascade delete for data integrity (orphaned comments/posts auto-deleted)
-- - Strategic indices on foreign keys and timestamps for performance
-- - Comprehensive field comments for documentation
-- 
-- Performance Notes:
-- - Foreign keys and timestamps are indexed for JOIN operations
-- - Large text fields (LONGTEXT) support posts and comments up to 4GB
-- - created_at and updated_at are indexed for sorting and filtering
-- ==========================================