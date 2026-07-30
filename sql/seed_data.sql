INSERT INTO users (user_id, email, full_name, phone) VALUES
    ('MEMBER-001', 'member1@example.com', 'Neha Kapoor', '+91-9876543210'),
    ('MEMBER-002', 'member2@example.com', 'Arjun Mehta', '+91-9876543211')
ON CONFLICT (user_id) DO NOTHING;

INSERT INTO gym_classes (class_id, name, instructor, scheduled_at, capacity_total, capacity_available) VALUES
    ('CLASS-001', 'Sunrise Yoga', 'Meera Nair', '2026-08-05 06:30:00', 20, 20),
    ('CLASS-002', 'HIIT Bootcamp', 'Karan Singh', '2026-08-05 18:00:00', 15, 15)
ON CONFLICT (class_id) DO NOTHING;
