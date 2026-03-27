-- Student Schedule Card 2.0 - schema MariaDB
-- Crea un database separato per l'app
CREATE DATABASE IF NOT EXISTS student_schedule CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE student_schedule;

-- Tabella utenti / partecipanti
CREATE TABLE IF NOT EXISTS `schedule_users` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `name` VARCHAR(100) NOT NULL,
  `role` ENUM('student','adult','others') NOT NULL DEFAULT 'student',
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `notify_service` VARCHAR(255) DEFAULT NULL,
  `tts_media_player` VARCHAR(255) DEFAULT NULL,
  `mobile_device_id` VARCHAR(255) DEFAULT NULL,
  `meta` JSON DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_schedule_users_name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Tabella eventi / attività
CREATE TABLE IF NOT EXISTS `schedule_events` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` INT UNSIGNED NOT NULL,
  `title` VARCHAR(200) NOT NULL,
  `description` TEXT DEFAULT NULL,
  `category` VARCHAR(80) DEFAULT 'general',
  `location` VARCHAR(150) DEFAULT NULL,
  `start_at` DATETIME NOT NULL,
  `end_at` DATETIME NOT NULL,
  `is_all_day` TINYINT(1) NOT NULL DEFAULT 0,
  `repeat_rule` VARCHAR(120) DEFAULT NULL,
  `notify_before` INT UNSIGNED DEFAULT 10,
  `notify_channels` JSON DEFAULT JSON_ARRAY('mobile'),
  `status` ENUM('scheduled','ongoing','completed','cancelled') NOT NULL DEFAULT 'scheduled',
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `metadata` JSON DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_schedule_events_user_id` (`user_id`),
  KEY `idx_schedule_events_start_at` (`start_at`),
  CONSTRAINT `fk_schedule_events_user_id` FOREIGN KEY (`user_id`) REFERENCES `schedule_users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Tabella notifiche programmata / eseguita
CREATE TABLE IF NOT EXISTS `schedule_notifications` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `event_id` INT UNSIGNED NOT NULL,
  `user_id` INT UNSIGNED NOT NULL,
  `scheduled_at` DATETIME NOT NULL,
  `attempt_at` DATETIME NULL,
  `status` ENUM('pending','sent','failed','skipped') NOT NULL DEFAULT 'pending',
  `channel` VARCHAR(80) NOT NULL,
  `payload` JSON DEFAULT NULL,
  `result` TEXT DEFAULT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_schedule_notifications_event_id` (`event_id`),
  KEY `idx_schedule_notifications_scheduled_at` (`scheduled_at`),
  CONSTRAINT `fk_schedule_notifications_event_id` FOREIGN KEY (`event_id`) REFERENCES `schedule_events` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_schedule_notifications_user_id` FOREIGN KEY (`user_id`) REFERENCES `schedule_users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Esempio dati iniziali
INSERT IGNORE INTO `schedule_users` (`name`,`role`,`notify_service`,`tts_media_player`,`mobile_device_id`) VALUES
(1, 'Riccardo', 'student', 1, 'notify.mobile_app_sm_a536b', 'media_player.tv_ue43j5500_2', 'sm_a536b', NULL, '2026-03-27 14:58:20', '2026-03-27 15:00:54'),
('Bob','adult','notify.mobile_app_bob_phone','media_player.salotto','device_id_bob');

INSERT IGNORE INTO `schedule_events` (`user_id`,`title`,`description`,`category`,`location`,`start_at`,`end_at`,`repeat_rule`,`notify_before`,`notify_channels`) VALUES
(1,'Matematica in classe','Lezione di algebra, compiti e spiegazione nuovo argomento.','school','Scuola','2026-04-01 08:30:00','2026-04-01 09:15:00','FREQ=WEEKLY;BYDAY=MO,WE,FR',15,JSON_ARRAY('mobile','tts')),
(1,'Pianoforte','Lezione privata di pianoforte.','extra','Centro musica','2026-04-01 17:00:00','2026-04-01 18:00:00',NULL,30,JSON_ARRAY('mobile')),
(2,'Spesa settimanale','Lista generi alimentari + prodotti per la casa.','home','Supermercato','2026-04-01 19:00:00','2026-04-01 20:00:00',NULL,120,JSON_ARRAY('mobile','tts'));
