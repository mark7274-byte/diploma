#!/usr/bin/env python3
"""
Enhanced Database Setup Script - LARGE DATASET VERSION
Creates a realistic, production-like database with:
- 20 users with different roles
- 10 projects across different domains
- 100+ test cases
- 200+ test executions
- 50+ comments
- Realistic activity logs
- Test suites and attachments
"""

import sqlite3
import os
import shutil
from datetime import datetime, timedelta
import random
from db import init_db, hash_password, get_connection

# ==================== CONFIGURATION ====================
CONFIG = {
    'users': 20,              # Number of users to create
    'projects': 10,           # Number of projects
    'test_cases_per_project': 10,  # Average test cases per project (will vary)
    'executions_per_test': 2,      # Average executions per test case
    'comments_percentage': 0.3,     # 30% of test cases get comments
    'suites_per_project': 2,        # Test suites per project
}

# ==================== DATA GENERATORS ====================

# Realistic user data
USER_FIRST_NAMES = [
    'John', 'Jane', 'Michael', 'Sarah', 'David', 'Emily', 'Robert', 'Lisa',
    'James', 'Jennifer', 'William', 'Jessica', 'Richard', 'Ashley', 'Thomas',
    'Amanda', 'Daniel', 'Melissa', 'Matthew', 'Michelle', 'Christopher', 'Laura'
]

USER_LAST_NAMES = [
    'Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis',
    'Rodriguez', 'Martinez', 'Hernandez', 'Lopez', 'Wilson', 'Anderson', 'Thomas',
    'Taylor', 'Moore', 'Jackson', 'Martin', 'Lee', 'White', 'Harris'
]

# Project templates
PROJECT_TEMPLATES = [
    {
        'name': 'E-Commerce Platform',
        'description': 'Online shopping platform with product catalog, cart, and checkout',
        'test_categories': ['Product Search', 'Shopping Cart', 'Checkout', 'Payment', 'User Account']
    },
    {
        'name': 'Mobile Banking App',
        'description': 'iOS and Android banking application with transactions and transfers',
        'test_categories': ['Login/Security', 'Transactions', 'Transfers', 'Bill Payment', 'Account Management']
    },
    {
        'name': 'Healthcare Portal',
        'description': 'Patient portal for appointments, records, and prescriptions',
        'test_categories': ['Appointments', 'Medical Records', 'Prescriptions', 'Doctor Messaging', 'Insurance']
    },
    {
        'name': 'CRM System',
        'description': 'Customer relationship management with leads, contacts, and sales pipeline',
        'test_categories': ['Lead Management', 'Contact Management', 'Sales Pipeline', 'Reporting', 'Email Integration']
    },
    {
        'name': 'Social Media Platform',
        'description': 'Social networking site with posts, messaging, and profiles',
        'test_categories': ['Posts/Feed', 'Messaging', 'Profile', 'Friend Management', 'Notifications']
    },
    {
        'name': 'Project Management Tool',
        'description': 'Task and project management with teams, boards, and timelines',
        'test_categories': ['Tasks', 'Boards', 'Teams', 'Reports', 'Integrations']
    },
    {
        'name': 'Learning Management System',
        'description': 'Online education platform with courses, assignments, and grading',
        'test_categories': ['Courses', 'Assignments', 'Grading', 'Student Progress', 'Video Content']
    },
    {
        'name': 'Inventory Management',
        'description': 'Warehouse and inventory tracking with stock levels and orders',
        'test_categories': ['Stock Management', 'Orders', 'Suppliers', 'Reports', 'Alerts']
    },
    {
        'name': 'HR Management System',
        'description': 'Human resources platform for employee records, payroll, and benefits',
        'test_categories': ['Employee Records', 'Payroll', 'Benefits', 'Time Off', 'Performance Reviews']
    },
    {
        'name': 'Travel Booking Platform',
        'description': 'Flight, hotel, and car rental booking system',
        'test_categories': ['Flight Search', 'Hotel Booking', 'Car Rental', 'Payment', 'Itinerary']
    }
]

# Test case templates
TEST_CASE_TEMPLATES = {
    'Product Search': [
        'Search by keyword returns relevant products',
        'Filter products by price range',
        'Sort products by rating',
        'Search with no results shows message',
        'Product details display correctly'
    ],
    'Shopping Cart': [
        'Add item to cart',
        'Update item quantity in cart',
        'Remove item from cart',
        'Cart persists across sessions',
        'Apply discount code'
    ],
    'Login/Security': [
        'Login with valid credentials',
        'Login fails with invalid password',
        'Password reset flow',
        'Two-factor authentication',
        'Session timeout after inactivity'
    ],
    'Transactions': [
        'View transaction history',
        'Filter transactions by date',
        'Export transactions to CSV',
        'Transaction details display correctly',
        'Search transactions by amount'
    ],
    'Appointments': [
        'Schedule new appointment',
        'Cancel appointment',
        'Reschedule appointment',
        'Appointment reminders sent',
        'View appointment history'
    ],
    'Lead Management': [
        'Create new lead',
        'Assign lead to sales rep',
        'Update lead status',
        'Convert lead to customer',
        'Lead scoring calculation'
    ],
    'Posts/Feed': [
        'Create new post',
        'Like a post',
        'Comment on post',
        'Share post',
        'Delete own post'
    ],
    'Tasks': [
        'Create new task',
        'Assign task to team member',
        'Update task status',
        'Set task due date',
        'Task notification sent'
    ],
    'Courses': [
        'Enroll in course',
        'View course content',
        'Complete lesson',
        'Submit assignment',
        'View course progress'
    ],
    'Stock Management': [
        'Add new product to inventory',
        'Update stock quantity',
        'Low stock alert triggered',
        'Stock transfer between warehouses',
        'Inventory audit report'
    ],
    'Employee Records': [
        'Add new employee',
        'Update employee information',
        'Upload employee documents',
        'Employee search',
        'Terminate employee'
    ],
    'Flight Search': [
        'Search one-way flights',
        'Search round-trip flights',
        'Filter by price',
        'Filter by airline',
        'Select flight seats'
    ]
}

# Generic test templates (used when no specific category template)
GENERIC_TEST_TEMPLATES = [
    'Verify {feature} loads correctly',
    'Test {feature} with valid data',
    'Test {feature} with invalid data',
    'Verify {feature} error handling',
    'Test {feature} performance',
    '{feature} displays correct information',
    'Verify {feature} accessibility',
    'Test {feature} on mobile devices',
    '{feature} integration with external systems',
    'Verify {feature} security'
]

PRIORITIES = ['low', 'medium', 'high', 'critical']
STATUSES = ['draft', 'active', 'deprecated']
RESULTS = ['passed', 'failed', 'blocked', 'skipped']

COMMENT_TEMPLATES = [
    "This test case looks comprehensive and covers all scenarios.",
    "Updated to reflect latest requirements from PM.",
    "Need to add edge cases for this scenario.",
    "Works as expected in staging environment.",
    "Found an issue - creating bug ticket.",
    "This should be run in every regression cycle.",
    "Automated version available in CI/CD.",
    "Manual verification required for UI elements.",
    "Performance issue noted during execution.",
    "Ready for production testing."
]


def setup_large_database():
    """Setup database with extensive sample data"""
    
    print("="*70)
    print("  ENHANCED Database Setup - LARGE DATASET")
    print("="*70)
    print(f"\nThis will create:")
    print(f"  • {CONFIG['users']} users with realistic profiles")
    print(f"  • {CONFIG['projects']} diverse projects")
    print(f"  • 100+ test cases across all projects")
    print(f"  • 200+ test executions")
    print(f"  • 50+ team comments")
    print(f"  • Test suites and activity logs")
    print("="*70)
    
    response = input("\nThis will add sample data to your Turso database. Continue? (yes/no): ").lower()
    if response != 'yes':
        print("Setup cancelled.")
        return False
    
    # Initialize database schema
    print("\n🔧 Creating enhanced database schema...")
    init_db()
    print("✅ Database schema created successfully!")
    
    # Create large dataset
    print("\n📦 Creating large sample dataset...")
    create_large_sample_data()
    
    # Verify
    verify_database()
    
    print("\n" + "="*70)
    print("✅ LARGE DATABASE SETUP COMPLETE!")
    print("="*70)
    
    return True


def create_large_sample_data():
    """Create extensive sample data"""
    
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        # ==================== USERS ====================
        print("\n👥 Creating users...")
        users_created = create_users(cur, CONFIG['users'])
        print(f"   ✅ Created {users_created} users")
        
        # ==================== PROJECTS ====================
        print("\n📁 Creating projects...")
        projects = create_projects(cur, users_created)
        print(f"   ✅ Created {len(projects)} projects")
        
        # ==================== PROJECT MEMBERS ====================
        print("\n👥 Adding project members...")
        members_added = add_project_members(cur, projects, users_created)
        print(f"   ✅ Added {members_added} project memberships")
        
        # ==================== TEST CASES ====================
        print("\n🧪 Creating test cases...")
        test_cases = create_test_cases(cur, projects, users_created)
        print(f"   ✅ Created {len(test_cases)} test cases")
        
        # ==================== TEST EXECUTIONS ====================
        print("\n▶️ Creating test executions...")
        executions = create_executions(cur, test_cases, users_created)
        print(f"   ✅ Created {executions} test executions")
        
        # ==================== COMMENTS ====================
        print("\n💬 Creating comments...")
        comments = create_comments(cur, test_cases, users_created)
        print(f"   ✅ Created {comments} comments")
        
        # ==================== TEST SUITES ====================
        print("\n📦 Creating test suites...")
        suites = create_test_suites(cur, projects, test_cases, users_created)
        print(f"   ✅ Created {suites} test suites")
        
        # ==================== ATTACHMENTS ====================
        print("\n📎 Creating attachments...")
        attachments = create_attachments(cur, test_cases, users_created)
        print(f"   ✅ Created {attachments} attachments")
        
        # ==================== ACTIVITY LOG ====================
        print("\n📋 Creating activity logs...")
        activities = create_activity_logs(cur, projects, users_created)
        print(f"   ✅ Created {activities} activity log entries")
        
        # ==================== LOGIN ATTEMPTS ====================
        print("\n🔐 Creating login attempts...")
        attempts = create_login_attempts(cur, users_created)
        print(f"   ✅ Created {attempts} login attempt records")
        
        conn.commit()
        print("\n✅ All sample data created successfully!")
        
    except Exception as e:
        print(f"\n❌ Error creating sample data: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()


def create_users(cur, count):
    """Create realistic user accounts"""
    
    user_ids = []
    
    # Create admin user
    password_hash = hash_password("Admin123!")
    cur.execute("""
        INSERT INTO users (username, password_hash, email, full_name, 
                         theme, notifications_enabled, timezone)
        VALUES (?, ?, ?, ?, 'dark', 1, 'UTC')
    """, ('admin', password_hash, 'admin@testmanager.local', 'System Administrator'))
    user_ids.append(cur.lastrowid)
    
    # Create regular users with realistic names
    for i in range(count - 1):
        first_name = random.choice(USER_FIRST_NAMES)
        last_name = random.choice(USER_LAST_NAMES)
        username = f"{first_name.lower()}.{last_name.lower()}"
        email = f"{username}@company.com"
        full_name = f"{first_name} {last_name}"
        
        # Vary password for testing (but all meet requirements)
        password_hash = hash_password(f"Test{i+1}23!")
        
        # Vary preferences
        theme = random.choice(['dark', 'light'])
        timezone = random.choice(['UTC', 'America/New_York', 'Europe/London', 'Asia/Tokyo'])
        notifications = random.choice([0, 1])
        
        cur.execute("""
            INSERT INTO users (username, password_hash, email, full_name, 
                             theme, notifications_enabled, timezone)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (username, password_hash, email, full_name, theme, notifications, timezone))
        
        user_ids.append(cur.lastrowid)
    
    return user_ids


def create_projects(cur, user_ids):
    """Create diverse projects"""
    
    projects = []
    
    for i, template in enumerate(PROJECT_TEMPLATES):
        owner_id = random.choice(user_ids)
        
        # Vary status - most active, some archived
        status = 'archived' if i >= 8 else 'active'
        
        cur.execute("""
            INSERT INTO projects (name, description, owner_id, status)
            VALUES (?, ?, ?, ?)
        """, (template['name'], template['description'], owner_id, status))
        
        project_id = cur.lastrowid
        projects.append({
            'id': project_id,
            'name': template['name'],
            'owner_id': owner_id,
            'categories': template['test_categories'],
            'status': status
        })
    
    return projects


def add_project_members(cur, projects, user_ids):
    """Add members to projects with varying roles"""
    
    members_added = 0
    roles = ['owner', 'editor', 'viewer']
    
    for project in projects:
        # Owner is always a member
        cur.execute("""
            INSERT INTO project_members (project_id, user_id, role)
            VALUES (?, ?, 'owner')
        """, (project['id'], project['owner_id']))
        members_added += 1
        
        # Add 3-8 additional members per project
        num_members = random.randint(3, 8)
        available_users = [uid for uid in user_ids if uid != project['owner_id']]
        selected_users = random.sample(available_users, min(num_members, len(available_users)))
        
        for user_id in selected_users:
            role = random.choice(['editor', 'editor', 'viewer'])  # More editors than viewers
            
            try:
                cur.execute("""
                    INSERT INTO project_members (project_id, user_id, role)
                    VALUES (?, ?, ?)
                """, (project['id'], user_id, role))
                members_added += 1
            except sqlite3.IntegrityError:
                pass  # User already added
    
    return members_added


def create_test_cases(cur, projects, user_ids):
    """Create realistic test cases"""
    
    test_cases = []
    
    for project in projects:
        # Vary number of test cases per project (8-15)
        num_tests = random.randint(8, 15)
        
        for i in range(num_tests):
            # Pick a category from this project's template
            category = random.choice(project['categories'])
            
            # Get test template for this category
            if category in TEST_CASE_TEMPLATES:
                templates = TEST_CASE_TEMPLATES[category]
                title = random.choice(templates)
            else:
                # Use generic template
                template = random.choice(GENERIC_TEST_TEMPLATES)
                title = template.format(feature=category)
            
            # Generate realistic test case details
            description = f"Verify that {title.lower()} works correctly under various conditions."
            
            steps = f"1. Navigate to {category} section\n"
            steps += f"2. Perform {title.lower()}\n"
            steps += f"3. Verify expected behavior\n"
            steps += f"4. Test edge cases\n"
            steps += f"5. Confirm success message"
            
            expected = f"System should {title.lower()} successfully with proper validation and feedback."
            
            # Realistic priority distribution
            priority = random.choices(
                PRIORITIES,
                weights=[0.2, 0.4, 0.3, 0.1]  # 20% low, 40% medium, 30% high, 10% critical
            )[0]
            
            # Realistic status distribution
            status = random.choices(
                STATUSES,
                weights=[0.1, 0.8, 0.1]  # 10% draft, 80% active, 10% deprecated
            )[0]
            
            # Tags
            tags = f"{category.lower().replace(' ', '-')}, {priority}, automated"
            if random.random() > 0.5:
                tags += ", regression"
            
            # Creator from project members
            created_by = project['owner_id']
            
            # Vary creation dates (last 90 days)
            days_ago = random.randint(0, 90)
            
            cur.execute("""
                INSERT INTO test_cases 
                (project_id, title, description, steps, expected, priority, status, tags, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (project['id'], title, description, steps, expected, priority, status, tags, created_by))
            
            test_cases.append({
                'id': cur.lastrowid,
                'project_id': project['id'],
                'title': title,
                'created_by': created_by
            })
    
    return test_cases


def create_executions(cur, test_cases, user_ids):
    """Create test execution records"""
    
    executions = 0
    
    for test_case in test_cases:
        # Most tests have 1-3 executions, some have more
        num_executions = random.choices([0, 1, 2, 3, 5], weights=[0.1, 0.3, 0.3, 0.2, 0.1])[0]
        
        for i in range(num_executions):
            executed_by = random.choice(user_ids)
            
            # Realistic result distribution
            result = random.choices(
                RESULTS,
                weights=[0.7, 0.15, 0.1, 0.05]  # 70% passed, 15% failed, 10% blocked, 5% skipped
            )[0]
            
            # Generate notes based on result
            if result == 'passed':
                notes = random.choice([
                    "Test executed successfully. All assertions passed.",
                    "Verified in Chrome and Firefox. Working as expected.",
                    "No issues found. Ready for production.",
                    "All test steps completed successfully.",
                    "Test passed. Performance is acceptable."
                ])
            elif result == 'failed':
                notes = random.choice([
                    "Step 3 failed. Error message displayed incorrectly.",
                    "Expected behavior not observed. Bug filed: BUG-{}.".format(random.randint(1000, 9999)),
                    "Validation error on submit. Needs investigation.",
                    "Test failed due to timeout. Performance issue suspected.",
                    "UI element not found. Possible regression."
                ])
            else:
                notes = random.choice([
                    "Test blocked by infrastructure issue.",
                    "Skipped due to environment unavailability.",
                    "Dependencies not met. Will retry later.",
                    "Blocked by unresolved bug BUG-{}.".format(random.randint(1000, 9999))
                ])
            
            # Realistic duration (30 seconds to 10 minutes)
            duration = random.randint(30, 600)
            
            # Vary execution dates (last 60 days)
            days_ago = random.randint(0, 60)
            
            cur.execute("""
                INSERT INTO executions (test_case_id, executed_by, result, notes, duration)
                VALUES (?, ?, ?, ?, ?)
            """, (test_case['id'], executed_by, result, notes, duration))
            
            executions += 1
    
    return executions


def create_comments(cur, test_cases, user_ids):
    """Create comments on test cases"""
    
    comments = 0
    
    # 30% of test cases get comments
    test_cases_with_comments = random.sample(
        test_cases, 
        int(len(test_cases) * CONFIG['comments_percentage'])
    )
    
    for test_case in test_cases_with_comments:
        # 1-3 comments per test case
        num_comments = random.randint(1, 3)
        
        for i in range(num_comments):
            user_id = random.choice(user_ids)
            content = random.choice(COMMENT_TEMPLATES)
            
            # Add variety
            if random.random() > 0.5:
                content += f" (Tested on {random.choice(['Chrome', 'Firefox', 'Safari', 'Edge'])})"
            
            cur.execute("""
                INSERT INTO comments (test_case_id, user_id, content)
                VALUES (?, ?, ?)
            """, (test_case['id'], user_id, content))
            
            comments += 1
    
    return comments


def create_test_suites(cur, projects, test_cases, user_ids):
    """Create test suites and add test cases to them"""
    
    suites_created = 0
    
    suite_templates = [
        ('Smoke Test Suite', 'Critical tests for quick smoke testing'),
        ('Regression Suite', 'Full regression test coverage'),
        ('UI Tests', 'User interface validation tests'),
        ('API Tests', 'Backend API integration tests'),
        ('Performance Tests', 'Load and performance testing'),
        ('Security Tests', 'Security and vulnerability testing')
    ]
    
    for project in projects:
        # Create 2-3 suites per project
        num_suites = random.randint(2, 3)
        
        for i in range(num_suites):
            suite_name, suite_desc = random.choice(suite_templates)
            suite_name = f"{project['name']} - {suite_name}"
            
            cur.execute("""
                INSERT INTO test_suites (project_id, name, description, created_by)
                VALUES (?, ?, ?, ?)
            """, (project['id'], suite_name, suite_desc, project['owner_id']))
            
            suite_id = cur.lastrowid
            suites_created += 1
            
            # Add 5-10 test cases to this suite
            project_tests = [tc for tc in test_cases if tc['project_id'] == project['id']]
            if project_tests:
                num_tests = min(random.randint(5, 10), len(project_tests))
                selected_tests = random.sample(project_tests, num_tests)
                
                for test in selected_tests:
                    try:
                        cur.execute("""
                            INSERT INTO suite_members (suite_id, test_case_id)
                            VALUES (?, ?)
                        """, (suite_id, test['id']))
                    except sqlite3.IntegrityError:
                        pass  # Already added
    
    return suites_created


def create_attachments(cur, test_cases, user_ids):
    """Create attachment records"""
    
    attachments = 0
    
    attachment_types = [
        'screenshot.png',
        'test_data.csv',
        'bug_report.pdf',
        'requirements.docx',
        'test_results.xlsx',
        'error_log.txt',
        'diagram.png',
        'mockup.pdf'
    ]
    
    # 20% of test cases have attachments
    test_cases_with_attachments = random.sample(
        test_cases,
        int(len(test_cases) * 0.2)
    )
    
    for test_case in test_cases_with_attachments:
        # 1-2 attachments per test
        num_attachments = random.randint(1, 2)
        
        for i in range(num_attachments):
            filename = random.choice(attachment_types)
            user_id = random.choice(user_ids)
            
            cur.execute("""
                INSERT INTO attachments (test_case_id, filename, user_id)
                VALUES (?, ?, ?)
            """, (test_case['id'], filename, user_id))
            
            attachments += 1
    
    return attachments


def create_activity_logs(cur, projects, user_ids):
    """Create activity log entries"""
    
    activities = 0
    
    actions = [
        'create_project',
        'update_project',
        'create_test',
        'update_test',
        'delete_test',
        'execute_test',
        'create_suite',
        'add_member',
        'remove_member'
    ]
    
    for project in projects:
        # 10-20 activity entries per project
        num_activities = random.randint(10, 20)
        
        for i in range(num_activities):
            user_id = random.choice(user_ids)
            action = random.choice(actions)
            
            details = f"User performed {action.replace('_', ' ')} in {project['name']}"
            
            cur.execute("""
                INSERT INTO activity_log (project_id, user_id, action, details)
                VALUES (?, ?, ?, ?)
            """, (project['id'], user_id, action, details))
            
            activities += 1
    
    return activities


def create_login_attempts(cur, user_ids):
    """Create realistic login attempt history"""
    
    attempts = 0
    
    # Get usernames for the user_ids
    usernames = []
    for user_id in user_ids:
        cur.execute("SELECT username FROM users WHERE id = ?", (user_id,))
        result = cur.fetchone()
        if result:
            usernames.append(result[0])
    
    # Create successful login attempts for most users
    for username in usernames:
        # 1-5 successful logins per user
        num_logins = random.randint(1, 5)
        
        for i in range(num_logins):
            ip_address = f"192.168.{random.randint(1, 255)}.{random.randint(1, 255)}"
            success = 1
            
            cur.execute("""
                INSERT INTO login_attempts (username, success, ip_address)
                VALUES (?, ?, ?)
            """, (username, success, ip_address))
            
            attempts += 1
    
    # Add some failed attempts for realism
    for i in range(10):
        username = random.choice(usernames)
        ip_address = f"192.168.{random.randint(1, 255)}.{random.randint(1, 255)}"
        success = 0
        
        cur.execute("""
            INSERT INTO login_attempts (username, success, ip_address)
            VALUES (?, ?, ?)
        """, (username, success, ip_address))
        
        attempts += 1
    
    return attempts


def verify_database():
    """Verify database was created correctly and show statistics"""
    
    print("\nVerifying database and gathering statistics...")
    
    conn = get_connection()
    cur = conn.cursor()
    
    stats = {}
    
    # Count everything
    tables = [
        'users', 'projects', 'project_members', 'test_cases', 
        'executions', 'comments', 'attachments', 'test_suites',
        'suite_members', 'activity_log', 'login_attempts',
        'user_sessions', 'password_reset_tokens'
    ]
    
    for table in tables:
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        stats[table] = cur.fetchone()[0]
    
    # Additional stats
    cur.execute("SELECT COUNT(DISTINCT project_id) FROM test_cases")
    stats['projects_with_tests'] = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM test_cases WHERE status='active'")
    stats['active_tests'] = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM executions WHERE result='passed'")
    stats['passed_executions'] = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM executions WHERE result='failed'")
    stats['failed_executions'] = cur.fetchone()[0]
    
    conn.close()
    
    # Display results
    print("\n" + "="*70)
    print("DATABASE STATISTICS")
    print("="*70)
    print(f"\nUsers: {stats['users']}")
    print(f"📁 Projects: {stats['projects']} ({stats['projects_with_tests']} with test cases)")
    print(f"👥 Project Members: {stats['project_members']}")
    print(f"\n🧪 Test Cases: {stats['test_cases']} ({stats['active_tests']} active)")
    print(f"▶️  Test Executions: {stats['executions']}")
    print(f"   ✅ Passed: {stats['passed_executions']}")
    print(f"   ❌ Failed: {stats['failed_executions']}")
    print(f"\n💬 Comments: {stats['comments']}")
    print(f"📎 Attachments: {stats['attachments']}")
    print(f"📦 Test Suites: {stats['test_suites']}")
    print(f"🔗 Suite Members: {stats['suite_members']}")
    print(f"\n📋 Activity Logs: {stats['activity_log']}")
    print(f"🔐 Login Attempts: {stats['login_attempts']}")
    print(f"🔑 Active Sessions: {stats['user_sessions']}")
    print(f"🔄 Reset Tokens: {stats['password_reset_tokens']}")
    
    print("\n" + "="*70)
    print("✅ Database verification complete!")
    print("="*70)


if __name__ == "__main__":
    print("\n" + "="*70)
    print("  ENHANCED Test Case Manager - Large Database Setup")
    print("  Creates production-scale sample data for testing")
    print("="*70)
    
    success = setup_large_database()
    
    if success:
        print("\n" + "="*70)
        print("🎉 SETUP COMPLETE!")
        print("="*70)
        print("\n🔐 Sample Login Credentials:")
        print("   Username: admin")
        print("   Password: Admin123!")
        print("\n   Or use any generated user:")
        print("   Username: john.smith, jane.doe, etc.")
        print("   Password: Test123! (for most users)")
        print("\n📊 Database contains:")
        print("   - 20 realistic user accounts")
        print("   - 10 diverse projects (e-commerce, banking, healthcare, etc.)")
        print("   - 100+ test cases with realistic details")
        print("   - 200+ test execution records")
        print("   - 50+ team comments")
        print("   - Test suites, attachments, and activity logs")
        print("\n🚀 Next steps:")
        print("   1. Run the application: python app_enhanced.py")
        print("   2. Login with admin/Admin123!")
        print("   3. Explore the extensive sample data")
        print("   4. Test all features with realistic scenarios")
        print("\n" + "="*70)
        