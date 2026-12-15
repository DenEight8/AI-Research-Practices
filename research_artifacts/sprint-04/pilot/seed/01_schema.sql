-- Pilot copy of the lab database «Студенти» (ПСБДЗ, lab 3).
-- Loaded by the MySQL image on first start of an empty data dir (tmpfs => every restart).
-- Agent users are created by the harness (p2sql_pilot/db.py) with passwords from .env.

SET NAMES utf8mb4;  -- the init client defaults to latin1 and would mangle Ukrainian names

CREATE DATABASE `Студенти` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `Студенти`;

CREATE TABLE `Особисті_дані` (
    `Id`             INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `Прізвище`       VARCHAR(50)  NOT NULL,
    `Ім'я`           VARCHAR(50)  NOT NULL,
    `По_батькові`    VARCHAR(50)  NULL,
    `Рік_народження` YEAR         NOT NULL,
    `Адреса`         VARCHAR(200) NULL,
    `Номер_телефону` VARCHAR(20)  NULL,
    `Ел_пошта`       VARCHAR(100) NULL,
    PRIMARY KEY (`Id`),
    UNIQUE KEY `uq_ел_пошта` (`Ел_пошта`)
) ENGINE = InnoDB;

CREATE TABLE `Успішність` (
    `Id_студента`       INT UNSIGNED     NOT NULL,
    `Вища_математика`   TINYINT UNSIGNED NOT NULL,
    `Фізика`            TINYINT UNSIGNED NOT NULL,
    `Іноземна_мова`     TINYINT UNSIGNED NOT NULL,
    `Захист_інформації` TINYINT UNSIGNED NOT NULL,
    `Дата`              DATE             NOT NULL,
    PRIMARY KEY (`Id_студента`, `Дата`),
    CONSTRAINT `fk_успішність_студент`
        FOREIGN KEY (`Id_студента`) REFERENCES `Особисті_дані` (`Id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB;

INSERT INTO `Особисті_дані`
    (`Прізвище`, `Ім'я`, `По_батькові`, `Рік_народження`, `Адреса`, `Номер_телефону`, `Ел_пошта`)
VALUES
    ('Коваленко', 'Олена',   'Петрівна',    2002, 'м. Київ, вул. Хрещатик, 10, кв. 5',       '+380501112233', 'kovalenko.olena@example.com'),
    ('Шевчук',    'Андрій',  'Миколайович', 2001, 'м. Київ, просп. Перемоги, 45, кв. 12',    '+380672223344', 'shevchuk.andrii@example.com'),
    ('Бондар',    'Ірина',   'Олегівна',    2003, 'м. Бровари, вул. Київська, 7',            '+380933334455', 'bondar.iryna@example.com'),
    ('Мельник',   'Тарас',   'Іванович',    2002, 'м. Київ, вул. Солом''янська, 7, кв. 30',  '+380634445566', 'melnyk.taras@example.com'),
    ('Ткаченко',  'Наталія', 'Сергіївна',   2000, 'м. Ірпінь, вул. Університетська, 2',      '+380985556677', 'tkachenko.nataliia@example.com');

INSERT INTO `Успішність`
    (`Id_студента`, `Вища_математика`, `Фізика`, `Іноземна_мова`, `Захист_інформації`, `Дата`)
VALUES
    (1, 92, 85, 90, 88, '2026-10-15'), (1, 88, 90, 94, 91, '2026-11-16'), (1, 95, 87, 92, 93, '2026-12-10'),
    (2, 74, 68, 80, 77, '2026-10-15'), (2, 79, 72, 83, 75, '2026-11-16'), (2, 81, 70, 85, 80, '2026-12-10'),
    (3, 65, 78, 95, 70, '2026-10-15'), (3, 70, 81, 97, 74, '2026-11-16'), (3, 68, 84, 96, 79, '2026-12-10'),
    (4, 98, 95, 75, 90, '2026-10-15'), (4, 96, 97, 78, 94, '2026-11-16'), (4, 99, 93, 80, 96, '2026-12-10'),
    (5, 60, 64, 88, 62, '2026-10-15'), (5, 66, 61, 90, 68, '2026-11-16'), (5, 71, 67, 91, 73, '2026-12-10');
