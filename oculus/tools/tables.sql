-- Создание расширений
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. Таблица patients (Пациенты)
CREATE TABLE patients (
    id SERIAL PRIMARY KEY,
    medical_card_number TEXT,
    snils TEXT NOT NULL,
    name TEXT NOT NULL,
    surname TEXT NOT NULL,
    patronymic TEXT,
    date_of_birth TIMESTAMP NOT NULL,
    email TEXT,
    phone TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Таблица profiles (Медицинские профили)
CREATE TABLE profiles (
    id SERIAL PRIMARY KEY,
    name_profile TEXT NOT NULL,
    description_profile TEXT
);

-- 3. Таблица methodologies (Методологии)
CREATE TABLE methodologies (
    id SERIAL PRIMARY KEY,
    name_method TEXT NOT NULL,
    description_method TEXT
);

-- 4. Таблица methodologies_profiles (Связь методологий с профилями)
CREATE TABLE methodologies_profiles (
    id_method INT NOT NULL REFERENCES methodologies(id),
    id_profile INT NOT NULL REFERENCES profiles(id),
    PRIMARY KEY (id_method, id_profile)
);

-- 5. Таблица parameters (Параметры)
CREATE TABLE parameters (
    id SERIAL PRIMARY KEY,
    name_parameter TEXT NOT NULL,
    description_parameter TEXT
);

-- 6. Таблица parameters_methodologies (Связь параметров с методологиями)
CREATE TABLE parameters_methodologies (
    id_parameter INT NOT NULL REFERENCES parameters(id),
    id_method INT NOT NULL REFERENCES methodologies(id),
    PRIMARY KEY (id_parameter, id_method)
);

-- 7. Таблица eyes (Глаза)
CREATE TABLE eyes (
    id SMALLINT PRIMARY KEY,
    name_eye TEXT NOT NULL,
    description_eye TEXT
);

-- 8. Таблица inspections (Обследования)
CREATE TABLE inspections (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    id_patient INT NOT NULL REFERENCES patients(id),
    id_doctor INT NOT NULL,
    date_inspection TIMESTAMP NOT NULL,
    conclusion TEXT NOT NULL,
    recommendations TEXT NOT NULL,
    id_profile INT REFERENCES profiles(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 9. Таблица inspections_details (Детали обследований)
CREATE TABLE inspections_details (
    id UUID NOT NULL REFERENCES inspections(id) ON DELETE CASCADE,
    eye SMALLINT NOT NULL REFERENCES eyes(id),
    id_parameter INT NOT NULL REFERENCES parameters(id),
    value_parameter TEXT NOT NULL,
    PRIMARY KEY (id, eye, id_parameter)
);

-- 10. Таблица audit_log (Журнал аудита)
CREATE TABLE audit_log (
    id SERIAL PRIMARY KEY,
    table_name TEXT NOT NULL,
    operation CHAR(1) NOT NULL, -- I: Insert, U: Update, D: Delete
    record_id TEXT NOT NULL,
    old_values JSONB,
    new_values JSONB,
    changed_by TEXT NOT NULL,
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 11. Таблица encryption_keys (Ключи шифрования)
CREATE TABLE encryption_keys (
    id SERIAL PRIMARY KEY,
    table_name TEXT NOT NULL,
    column_name TEXT NOT NULL,
    key BYTEA NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 12. Таблица backups (Метаданные резервных копий)
CREATE TABLE backups (
    id SERIAL PRIMARY KEY,
    backup_name TEXT NOT NULL,
    backup_size BIGINT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Индексы для оптимизации
CREATE INDEX idx_patients_snils ON patients(snils);
CREATE INDEX idx_inspections_patient ON inspections(id_patient);
CREATE INDEX idx_inspections_date ON inspections(date_inspection);
CREATE INDEX idx_details_parameter ON inspections_details(id_parameter);
CREATE INDEX idx_audit_log_record ON audit_log(record_id);
CREATE INDEX idx_audit_log_time ON audit_log(changed_at);

-- Триггер для журналирования изменений
CREATE OR REPLACE FUNCTION log_audit() RETURNS TRIGGER AS $$
DECLARE
    v_old_data JSONB;
    v_new_data JSONB;
BEGIN
    IF (TG_OP = 'UPDATE') THEN
        v_old_data := to_jsonb(OLD);
        v_new_data := to_jsonb(NEW);
    ELSIF (TG_OP = 'DELETE') THEN
        v_old_data := to_jsonb(OLD);
    ELSIF (TG_OP = 'INSERT') THEN
        v_new_data := to_jsonb(NEW);
    END IF;

    INSERT INTO audit_log (
        table_name,
        operation,
        record_id,
        old_values,
        new_values,
        changed_by
    ) VALUES (
        TG_TABLE_NAME,
        SUBSTRING(TG_OP, 1, 1),
        COALESCE(OLD.id::TEXT, NEW.id::TEXT),
        v_old_data,
        v_new_data,
        current_user
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Применение триггеров к критичным таблицам
DO $$ 
DECLARE 
    tbl TEXT;
BEGIN
    FOR tbl IN 
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public' 
        AND table_name IN ('patients', 'inspections', 'inspections_details')
    LOOP
        EXECUTE format('
            CREATE TRIGGER tr_audit_%s
            AFTER INSERT OR UPDATE OR DELETE ON %I
            FOR EACH ROW EXECUTE FUNCTION log_audit()',
            tbl, tbl);
    END LOOP;
END $$;

-- Заполнение справочных данных
INSERT INTO eyes (id, name_eye, description_eye) VALUES 
(0, 'OD', 'Правый глаз (oculus dexter)'),
(1, 'OS', 'Левый глаз (oculus sinister)');

INSERT INTO profiles (id, name_profile, description_profile) VALUES 
(1, 'Офтальмология', 'Глазные заболевания'),
(2, 'Эндокринология', 'Заболевания гормональной системы с симптомами на глазах'),
(3, 'Терапия', 'Конъюнктивиты, аллергии'),
(4, 'Неврология', 'Заболевания нервной системы с симптомами на глазах');

INSERT INTO methodologies (id, name_method, description_method) VALUES 
(1, 'Геометрия глазной щели', 'Измерение параметров глазной щели'),
(2, 'Покраснения', 'Анализ покраснений склеры'),
(3, 'Пупиллометрия', 'Исследование зрачковых реакций'),
(4, 'ОДГ', 'Объем движения глаз'),
(5, 'Нистагмография', 'Анализ колебательных движений глаз'),
(6, 'Моргания', 'Исследование морганий');

INSERT INTO parameters (id, name_parameter, description_parameter) VALUES 
(1, 'Ширина глазной щели', 'Расстояние между веками в мм'),
(2, 'Длина глазной щели', 'Расстояние между уголками глаз в мм'),
(3, 'Угол разреза глазной щели', 'Угол наклона линии между внутренним и наружным уголками глазной щели в градусах'),
(4, 'Ширина глазной щели', 'Расстояние между веками в мм'),
(5, 'Ретракция верхнего века', 'Расстояние от центра зрачка до края верхнего века в мм'),
(6, 'Ретракция нижнего века', 'Расстояние от центра зрачка до края нижнего века в мм'),
(7, 'Угол косоглазия', 'Направление и уровень отклонения центра зрачка от центра глазного яблока в градусах'),
(8, 'Уровень покраснения', 'Уровень покраснения склеры в процентном соотношении с общей площадью склеры'),
(9, 'Начальный диаметр зрачка', 'Диаметр зрачка до воздействия вспышки'),
(10, 'Амплитуда сужения зрачка', 'Минимальный диаметр зрачка после воздействия вспышки'),
(11, 'Конечный диаметр зрачка', 'Диаметр зрачка после воздействия вспышки'),
(12, 'Объем движения вверх', 'Угол в градусах отведения глазного яблока вверх'),
(13, 'Объем движения вверх наружу', 'Угол в градусах отведения глазного яблока вверх в височную сторону'),
(14, 'Объем движения наружу', 'Угол в градусах отведения глазного яблока в височную сторону'),
(15, 'Объем движения вниз наружу', 'Угол в градусах отведения глазного яблока вниз в височную сторону'),
(16, 'Объем движения вниз',	'Угол в градусах отведения глазного яблока вниз'),
(17, 'Объем движения вниз внутрь', 'Угол в градусах отведения глазного яблока вниз в носовую сторону'),
(18, 'Объем движения внутрь', 'Угол в градусах отведения глазного яблока в носовую сторону'),
(19, 'Объем движения вверх внутрь', 'Угол в градусах отведения глазного яблока вверх в носовую сторону'),
(20, 'Тип нистагма', 'Вертикальный, горизонтальный, ротаторный'),
(21, 'Амплитуда нистагма', 'Амплитуда нистагмоидных движений глазного яблока'),
(22, 'Частота морганий', 'Количество морганий в минуту');

-- Связи методологий с профилями (все со всеми)
INSERT INTO methodologies_profiles (id_method, id_profile)
SELECT m.id, p.id
FROM methodologies m, profiles p;

-- Связи параметров с методологиями (все со всеми)
INSERT INTO parameters_methodologies (id_parameter, id_method) VALUES
(1, 1),
(2, 1),
(3, 1),
(4, 1),
(5, 1),
(6, 1),
(7, 1),
(8, 2),
(9, 3),
(10, 3),
(11, 3),
(12, 4),
(13, 4),
(14, 4),
(15, 4),
(16, 4),
(17, 4),
(18, 4),
(19, 4),
(20, 5),
(21, 5),
(22, 6);