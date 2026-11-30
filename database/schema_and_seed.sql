-- =====================================================================
--  FORMATIFY — Database Schema + Seed Data (SQLite 3)
-- =====================================================================
--  Contents : all tables (CREATE TABLE / INDEX statements) plus the
--             minimum seed data the app needs on first run:
--               * 1 organization  (code: COMSATS-LHR)
--               * 1 university, 4 departments, 13 admin settings
--               * 3 demo users  (admin / student / supervisor)
--               * 1 demo supervisor record
--               * 1 internal "__freeform_placeholder__" template
--             No real user data is included.
--
--  Demo logins (password hashes are SHA-256 + app salt):
--     admin@comsats.edu.pk       / admin123
--     student@comsats.edu.pk     / student123
--     supervisor@comsats.edu.pk  / supervisor123
--
--  How to use (only needed if you want to build the DB by hand —
--  the backend also creates and seeds it automatically on first start):
--     cd backend
--     sqlite3 formatify.db < ../database/schema_and_seed.sql
-- =====================================================================

PRAGMA foreign_keys=OFF;
BEGIN TRANSACTION;
CREATE TABLE universities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            country TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
INSERT INTO universities VALUES(1,'COMSATS University Islamabad','Pakistan','2026-11-30 13:55:15');
CREATE TABLE templates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            university_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            required_sections TEXT,
            formatting_rules TEXT,
            created_by INTEGER NOT NULL,
            org_id INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, department_id INTEGER,
            FOREIGN KEY (university_id) REFERENCES universities(id),
            FOREIGN KEY (created_by) REFERENCES users(id)
        );
INSERT INTO templates VALUES(1,1,'__freeform_placeholder__','Internal placeholder for analyze-without-template documents','[]','{"body_font": "Times New Roman", "body_size": 12, "body_line_spacing": 2.0, "heading1_font": "Times New Roman", "heading1_size": 16, "heading1_bold": true, "heading2_font": "Times New Roman", "heading2_size": 14, "heading2_bold": true, "heading3_font": "Times New Roman", "heading3_size": 12, "heading3_bold": true, "margin_top": 1.0, "margin_bottom": 1.0, "margin_left": 1.0, "margin_right": 1.0, "spacing_unit": "inch", "heading_numbering_style": "none"}',1,1,'2026-11-30 13:55:15',NULL);
CREATE TABLE documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            template_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            detected_sections TEXT,
            missing_sections TEXT,
            formatted_content TEXT,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, group_id INTEGER, frontmatter_domains TEXT, signature_path TEXT, frontmatter_detection TEXT, is_freeform INTEGER DEFAULT 0, formatted_file_path TEXT, draft_title TEXT, draft_content TEXT, org_id INTEGER DEFAULT 1,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (template_id) REFERENCES templates(id)
        );
CREATE TABLE google_drive_tokens (
            user_id INTEGER PRIMARY KEY,
            access_token TEXT NOT NULL,
            refresh_token TEXT,
            token_expiry TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
CREATE TABLE file_sync_status (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            source TEXT,
            sync_status TEXT,
            google_drive_id TEXT,
            last_synced TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (document_id) REFERENCES documents(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
CREATE TABLE image_analysis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            image_path TEXT NOT NULL,
            is_safe BOOLEAN DEFAULT TRUE,
            confidence_score REAL,
            analysis_result TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (document_id) REFERENCES documents(id)
        );
CREATE TABLE departments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            code TEXT NOT NULL,
            min_members INTEGER DEFAULT 1,
            max_members INTEGER DEFAULT 3,
            max_groups_per_supervisor INTEGER DEFAULT 6,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        , org_id INTEGER DEFAULT 1);
INSERT INTO departments VALUES(1,'Computer Science','CS',1,3,6,'2026-11-30 13:55:15',1);
INSERT INTO departments VALUES(2,'Electrical Engineering','EE',1,4,6,'2026-11-30 13:55:15',1);
INSERT INTO departments VALUES(3,'Software Engineering','SE',1,3,6,'2026-11-30 13:55:15',1);
INSERT INTO departments VALUES(4,'Master of Business Administration','MBA',1,2,6,'2026-11-30 13:55:15',1);
CREATE TABLE deadlines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            due_date DATE NOT NULL,
            department_id INTEGER,
            applies_to_all INTEGER DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP, org_id INTEGER DEFAULT 1, target_semester INTEGER,
            FOREIGN KEY (department_id) REFERENCES departments(id)
        );
CREATE TABLE admin_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
INSERT INTO admin_settings VALUES('system_name','FORMATIFY Admin Panel','2026-11-30 13:55:15');
INSERT INTO admin_settings VALUES('version','3.0.0','2026-11-30 13:55:15');
INSERT INTO admin_settings VALUES('environment','production','2026-11-30 13:55:15');
INSERT INTO admin_settings VALUES('email_notifications','true','2026-11-30 13:55:15');
INSERT INTO admin_settings VALUES('system_notifications','true','2026-11-30 13:55:15');
INSERT INTO admin_settings VALUES('maintenance_mode','false','2026-11-30 13:55:15');
INSERT INTO admin_settings VALUES('api_rate_limit','10000','2026-11-30 13:55:15');
INSERT INTO admin_settings VALUES('api_timeout_seconds','30','2026-11-30 13:55:15');
INSERT INTO admin_settings VALUES('max_file_size_mb','100','2026-11-30 13:55:15');
INSERT INTO admin_settings VALUES('university_name','Your University Name','2026-11-30 13:55:15');
INSERT INTO admin_settings VALUES('department_name','Your Department','2026-11-30 13:55:15');
INSERT INTO admin_settings VALUES('session','Fall 2025','2026-11-30 13:55:15');
INSERT INTO admin_settings VALUES('logo_path','','2026-11-30 13:55:15');
CREATE TABLE fyp_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            supervisor_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            project_title TEXT,
            status TEXT DEFAULT 'accepted',
            progress REAL DEFAULT 0,
            member_names TEXT,
            deadline_date DATE,
            student_contact_email TEXT,
            department_id INTEGER,
            plagiarism_flagged INTEGER DEFAULT 0,
            plagiarism_flag_reason TEXT,
            plagiarism_flagged_at DATETIME,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP, cosupervisor_name TEXT, current_semester INTEGER, is_graduated INTEGER DEFAULT 0, org_id INTEGER DEFAULT 1,
            FOREIGN KEY (supervisor_id) REFERENCES supervisors(id),
            FOREIGN KEY (department_id) REFERENCES departments(id)
        );
CREATE TABLE assignment_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            supervisor_id INTEGER NOT NULL,
            group_name TEXT NOT NULL,
            project_title TEXT,
            student_leader_name TEXT,
            student_leader_email TEXT,
            member_names TEXT,
            department_id INTEGER,
            status TEXT DEFAULT 'pending',
            rejection_reason TEXT,
            fyp_group_id INTEGER,
            resolved_at DATETIME,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP, cosupervisor_name TEXT, change_reason TEXT, replaces_request_id INTEGER, org_id INTEGER DEFAULT 1,
            FOREIGN KEY (supervisor_id) REFERENCES supervisors(id),
            FOREIGN KEY (department_id) REFERENCES departments(id),
            FOREIGN KEY (fyp_group_id) REFERENCES fyp_groups(id)
        );
CREATE TABLE notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            recipient_email TEXT NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            type TEXT DEFAULT 'info',
            is_read INTEGER DEFAULT 0,
            related_type TEXT,
            related_id INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            org_id INTEGER DEFAULT 1, body TEXT, entity_type TEXT, payload_json TEXT, read_at DATETIME, dedupe_key TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
CREATE TABLE group_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            supervisor_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            filename TEXT,
            file_url TEXT,
            milestone TEXT,
            version_number INTEGER DEFAULT 1,
            plagiarism_score REAL,
            grammar_report_ref TEXT,
            status TEXT DEFAULT 'pending_review',
            submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP, source_document_id INTEGER,
            FOREIGN KEY (group_id) REFERENCES fyp_groups(id),
            FOREIGN KEY (supervisor_id) REFERENCES supervisors(id)
        );
CREATE TABLE group_replies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            supervisor_id INTEGER NOT NULL,
            sender_name TEXT NOT NULL,
            message TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (group_id) REFERENCES fyp_groups(id),
            FOREIGN KEY (supervisor_id) REFERENCES supervisors(id)
        );
CREATE TABLE group_milestones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            sort_order INTEGER NOT NULL DEFAULT 0,
            is_completed INTEGER DEFAULT 0,
            completed_at DATETIME,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP, dept_milestone_id INTEGER, rework_note TEXT, rework_at DATETIME, deadline_override DATE,
            FOREIGN KEY (group_id) REFERENCES fyp_groups(id)
        );
CREATE TABLE department_milestones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            org_id INTEGER DEFAULT 1,
            department_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            semester INTEGER NOT NULL,
            deadline_date DATE NOT NULL,
            sort_order INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1,
            created_by INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (department_id) REFERENCES departments(id)
        );
CREATE TABLE milestone_reminders_sent (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_milestone_id INTEGER NOT NULL,
            email TEXT NOT NULL,
            stage INTEGER NOT NULL,
            sent_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (group_milestone_id, email, stage)
        );
CREATE TABLE document_paragraphs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            sort_order INTEGER NOT NULL DEFAULT 0,
            text TEXT NOT NULL,
            block_type TEXT DEFAULT 'paragraph',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (document_id) REFERENCES group_documents(id)
        );
CREATE TABLE document_comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paragraph_id INTEGER NOT NULL,
            document_id INTEGER NOT NULL,
            supervisor_id INTEGER NOT NULL,
            comment_text TEXT NOT NULL,
            is_resolved INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            resolved_at DATETIME,
            parent_comment_id INTEGER,
            FOREIGN KEY (paragraph_id) REFERENCES document_paragraphs(id),
            FOREIGN KEY (document_id) REFERENCES group_documents(id),
            FOREIGN KEY (supervisor_id) REFERENCES supervisors(id),
            FOREIGN KEY (parent_comment_id) REFERENCES document_comments(id)
        );
CREATE TABLE final_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            supervisor_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            filename TEXT,
            status TEXT DEFAULT 'pending',
            analysis_report TEXT,
            source_document_id INTEGER,
            group_document_id INTEGER,
            student_contact_email TEXT,
            submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            resolved_at DATETIME,
            decision_note TEXT, org_id INTEGER DEFAULT 1,
            FOREIGN KEY (group_id) REFERENCES fyp_groups(id),
            FOREIGN KEY (supervisor_id) REFERENCES supervisors(id),
            FOREIGN KEY (source_document_id) REFERENCES documents(id)
        );
CREATE TABLE meeting_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            supervisor_id INTEGER NOT NULL,
            meeting_date DATE NOT NULL,
            topic TEXT NOT NULL,
            action_items TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (group_id) REFERENCES fyp_groups(id),
            FOREIGN KEY (supervisor_id) REFERENCES supervisors(id)
        );
CREATE TABLE remarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            document_id INTEGER,
            verdict TEXT NOT NULL,
            remark_text TEXT,
            created_by INTEGER NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (group_id) REFERENCES fyp_groups(id),
            FOREIGN KEY (document_id) REFERENCES group_documents(id),
            FOREIGN KEY (created_by) REFERENCES users(id)
        );
CREATE TABLE organizations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            code TEXT UNIQUE NOT NULL,
            type TEXT DEFAULT 'university',
            api_key TEXT UNIQUE NOT NULL,
            plan TEXT DEFAULT 'university',
            modules TEXT DEFAULT 'core,fyp',
            documents_used INTEGER DEFAULT 0,
            documents_limit INTEGER DEFAULT 999999,
            is_active INTEGER DEFAULT 1,
            primary_color TEXT DEFAULT '#7B61FF',
            logo_url TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
INSERT INTO organizations VALUES(1,'COMSATS University Islamabad','COMSATS-LHR','university','fmt_live_comsats_default','university','core,fyp',0,999999,1,'#7B61FF',NULL,'2026-11-30 13:55:15');
CREATE TABLE organization_modules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            org_id INTEGER NOT NULL,
            module_name TEXT NOT NULL,
            is_enabled INTEGER DEFAULT 1,
            FOREIGN KEY (org_id) REFERENCES organizations(id)
        );
INSERT INTO organization_modules VALUES(1,1,'core',1);
INSERT INTO organization_modules VALUES(2,1,'fyp',1);
CREATE TABLE IF NOT EXISTS "users" (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                email TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'student',
                university_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                department_id INTEGER,
                current_semester INTEGER,
                org_id INTEGER DEFAULT 1, is_graduated INTEGER DEFAULT 0,
                FOREIGN KEY (university_id) REFERENCES universities(id)
            );
INSERT INTO users VALUES(1,'admin','admin@comsats.edu.pk','48994d2426698882063cc9acc40c9ecbbd56985aae41678a54d2fdc4228736e8','admin',1,'2026-11-30 13:55:15',NULL,NULL,1,0);
INSERT INTO users VALUES(2,'student','student@comsats.edu.pk','e045554a7d18460541c4d8cb58d9a5ae130a1716e276ce5eb559a9712eba6f8f','student',1,'2026-11-30 13:55:15',NULL,NULL,1,0);
INSERT INTO users VALUES(3,'supervisor','supervisor@comsats.edu.pk','a976c1d5b1cffa94b3d048d90f68458a580ce86198c4cdb61e5e2a2f7f45a3e2','supervisor',1,'2026-11-30 13:55:15',NULL,NULL,1,0);
CREATE TABLE IF NOT EXISTS "supervisors" (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                department_id INTEGER NOT NULL,
                max_groups INTEGER DEFAULT 6,
                current_groups INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                org_id INTEGER DEFAULT 1,
                FOREIGN KEY (department_id) REFERENCES departments(id)
            );
INSERT INTO supervisors VALUES(1,'Demo Supervisor','supervisor@comsats.edu.pk',1,6,0,1,'2026-11-30 13:55:15',1);
CREATE TABLE IF NOT EXISTS "semester_deadlines" (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                semester INTEGER NOT NULL,
                deadline_date DATE NOT NULL,
                created_by INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                org_id INTEGER DEFAULT 1,
                FOREIGN KEY (created_by) REFERENCES users(id)
            );
CREATE TABLE deadline_reminders_sent (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        deadline_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        stage INTEGER NOT NULL DEFAULT 3,
        sent_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        UNIQUE (deadline_id, user_id, stage)
    );
CREATE TABLE collaboration_projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            template_id INTEGER NOT NULL,
            created_by INTEGER NOT NULL,
            invite_code TEXT UNIQUE NOT NULL,
            status TEXT DEFAULT 'active',
            merged_document_id INTEGER,
            merged_file_path TEXT,
            last_merge_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, base_document_path TEXT, base_document_id INTEGER, shared_snapshot_path TEXT, base_document_filename TEXT, org_id INTEGER DEFAULT 1,
            FOREIGN KEY (template_id) REFERENCES templates(id),
            FOREIGN KEY (created_by) REFERENCES users(id)
        );
CREATE TABLE project_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            role TEXT DEFAULT 'editor',
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(project_id, user_id),
            FOREIGN KEY (project_id) REFERENCES collaboration_projects(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
CREATE TABLE project_sections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            section_id TEXT NOT NULL,
            section_name TEXT NOT NULL,
            template_order INTEGER NOT NULL,
            heading_level INTEGER DEFAULT 1, draft_content TEXT,
            UNIQUE(project_id, section_id),
            FOREIGN KEY (project_id) REFERENCES collaboration_projects(id)
        );
CREATE TABLE section_commits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            section_id TEXT NOT NULL,
            author_id INTEGER NOT NULL,
            author_name TEXT NOT NULL,
            version_number INTEGER NOT NULL,
            content TEXT NOT NULL,
            commit_type TEXT DEFAULT 'save',
            parent_commit_id INTEGER,
            message TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES collaboration_projects(id),
            FOREIGN KEY (author_id) REFERENCES users(id)
        );
CREATE TABLE project_merges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            initiated_by INTEGER NOT NULL,
            status TEXT DEFAULT 'detecting',
            merged_file_path TEXT,
            document_id INTEGER,
            analysis_report TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES collaboration_projects(id),
            FOREIGN KEY (initiated_by) REFERENCES users(id)
        );
CREATE TABLE merge_conflicts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            merge_id INTEGER NOT NULL,
            conflict_type TEXT NOT NULL,
            section_id TEXT,
            section_name TEXT,
            related_section_id TEXT,
            related_section_name TEXT,
            details TEXT NOT NULL,
            resolution_content TEXT,
            resolved_by INTEGER,
            resolved_at TIMESTAMP,
            status TEXT DEFAULT 'pending',
            FOREIGN KEY (merge_id) REFERENCES project_merges(id)
        );
CREATE TABLE section_images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            section_id TEXT NOT NULL,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            uploaded_by INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES collaboration_projects(id),
            FOREIGN KEY (uploaded_by) REFERENCES users(id)
        );
CREATE TABLE project_activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            author_name TEXT NOT NULL,
            action TEXT NOT NULL,
            filename TEXT,
            details TEXT DEFAULT '{}',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES collaboration_projects(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
CREATE TABLE project_member_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            document_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(project_id, user_id),
            FOREIGN KEY (project_id) REFERENCES collaboration_projects(id),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (document_id) REFERENCES documents(id)
        );
CREATE TABLE super_admin_activity (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, text TEXT NOT NULL, org_id INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
DELETE FROM sqlite_sequence;
INSERT INTO sqlite_sequence VALUES('universities',1);
INSERT INTO sqlite_sequence VALUES('templates',1);
INSERT INTO sqlite_sequence VALUES('departments',4);
INSERT INTO sqlite_sequence VALUES('organizations',1);
INSERT INTO sqlite_sequence VALUES('organization_modules',2);
INSERT INTO sqlite_sequence VALUES('users',3);
INSERT INTO sqlite_sequence VALUES('supervisors',1);
INSERT INTO sqlite_sequence VALUES('semester_deadlines',0);
CREATE INDEX idx_notifications_user_read_created ON notifications(user_id, is_read, created_at DESC);
CREATE INDEX idx_notifications_user_dedupe ON notifications(user_id, dedupe_key);
CREATE UNIQUE INDEX idx_users_email_org
        ON users(email COLLATE NOCASE, org_id)
        ;
CREATE UNIQUE INDEX idx_users_username_org
        ON users(username COLLATE NOCASE, org_id)
        ;
CREATE UNIQUE INDEX idx_supervisors_email_org
        ON supervisors(email COLLATE NOCASE, org_id)
        ;
CREATE UNIQUE INDEX idx_semester_deadlines_org
        ON semester_deadlines(semester, org_id)
        ;
CREATE INDEX idx_section_commits_lookup
        ON section_commits(project_id, section_id, created_at)
    ;
CREATE INDEX idx_merge_conflicts_merge
        ON merge_conflicts(merge_id, status)
    ;
CREATE INDEX idx_section_images_lookup
        ON section_images(project_id, section_id)
    ;
CREATE INDEX idx_project_activity_lookup
        ON project_activity(project_id, created_at)
    ;
COMMIT;
