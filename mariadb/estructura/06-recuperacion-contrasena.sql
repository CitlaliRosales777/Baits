-- Aplicar exclusivamente en el escritor observado, conservando la replicación binaria.
USE apicore;
CREATE TABLE IF NOT EXISTS password_reset_limits (
  BucketHash CHAR(64) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
  Attempts INT UNSIGNED NOT NULL,
  ExpiresAt DATETIME NOT NULL,
  INDEX idx_reset_limit_expiry (ExpiresAt)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS password_resets (
  ResetId BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  UserId INT UNSIGNED NOT NULL,
  TokenHash CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL UNIQUE,
  AccountHash CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL COMMENT 'Vincula el enlace al correo y hash de contraseña vigentes',
  CreatedAt DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ExpiresAt DATETIME NOT NULL,
  ConsumedAt DATETIME NULL,
  INDEX idx_reset_user (UserId),
  INDEX idx_reset_expiry (ExpiresAt),
  CONSTRAINT fk_reset_user FOREIGN KEY (UserId) REFERENCES users(UserId) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS password_reset_outbox (
  MailId BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  ResetId BIGINT UNSIGNED NOT NULL,
  UserId INT UNSIGNED NOT NULL,
  Payload TEXT NULL COMMENT 'Base64 nonce+ciphertext+tag AES-256-GCM; nunca token en claro',
  State ENUM('pending','sending','sent','failed','cancelled') NOT NULL DEFAULT 'pending',
  Attempts TINYINT UNSIGNED NOT NULL DEFAULT 0,
  NextAttemptAt DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  LeaseUntil DATETIME NULL,
  LeaseOwner CHAR(32) CHARACTER SET ascii NULL,
  ExpiresAt DATETIME NOT NULL,
  SentAt DATETIME NULL,
  LastError VARCHAR(40) NULL COMMENT 'Código genérico, sin destinatarios ni errores del proveedor',
  INDEX idx_mail_due (State,NextAttemptAt),
  CONSTRAINT fk_mail_reset FOREIGN KEY (ResetId) REFERENCES password_resets(ResetId) ON DELETE CASCADE,
  CONSTRAINT fk_mail_user FOREIGN KEY (UserId) REFERENCES users(UserId) ON DELETE CASCADE
) ENGINE=InnoDB;
