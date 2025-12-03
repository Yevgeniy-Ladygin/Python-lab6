import sqlite3
from typing import List, Tuple, Optional
import sys

def get_connection(db_name: str = 'resistance.db'):
    conn = sqlite3.connect(db_name)
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS agents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codename TEXT UNIQUE NOT NULL,
            rank INTEGER NOT NULL CHECK (rank >= 1),
            skill TEXT NOT NULL,
            alive BOOLEAN NOT NULL DEFAULT 1
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS missions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            difficulty INTEGER NOT NULL CHECK (difficulty >= 1 AND difficulty <= 10),
            status TEXT NOT NULL CHECK (status IN ('планируется', 'в процессе', 'провалена', 'успешна')),
            assigned_agent INTEGER,
            FOREIGN KEY (assigned_agent) REFERENCES agents(id) ON DELETE CASCADE
        )
    ''')
    
    conn.commit()
    conn.close()
    print("Таблицы созданы успешно.")

def add_agent(codename: str, rank: int, skill: str) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('INSERT INTO agents (codename, rank, skill) VALUES (?, ?, ?)', (codename, rank, skill))
        conn.commit()
        print(f"Агент '{codename}' добавлен.")
        return True
    except sqlite3.IntegrityError:
        print(f"Ошибка: Позывной '{codename}' уже существует.")
        return False
    finally:
        conn.close()

def add_mission(title: str, difficulty: int, status: str, assigned_agent_id: Optional[int]) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('INSERT INTO missions (title, difficulty, status, assigned_agent) VALUES (?, ?, ?, ?)',
                       (title, difficulty, status, assigned_agent_id))
        conn.commit()
        print(f"Миссия '{title}' добавлена.")
        return True
    except sqlite3.IntegrityError:
        print("Ошибка: Агент не существует.")
        return False
    finally:
        conn.close()

def get_all_agents_sorted_by_rank():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM agents ORDER BY rank DESC')
    rows = cursor.fetchall()
    conn.close()
    print("Все агенты (отсортированы по рангу по убыванию):")
    print("ID | Codename | Rank | Skill | Alive")
    print("-" * 40)
    for row in rows:
        print(f"{row['id']} | {row['codename']} | {row['rank']} | {row['skill']} | {row['alive']}")

def get_alive_agents_higher_rank(n: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM agents WHERE alive = 1 AND rank > ? ORDER BY rank DESC', (n,))
    rows = cursor.fetchall()
    conn.close()
    print(f"Живые агенты с рангом > {n}:")
    print("ID | Codename | Rank | Skill | Alive")
    print("-" * 40)
    for row in rows:
        print(f"{row['id']} | {row['codename']} | {row['rank']} | {row['skill']} | {row['alive']}")

def get_missions_with_agents():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT m.id, m.title, m.difficulty, m.status, a.codename
        FROM missions m
        LEFT JOIN agents a ON m.assigned_agent = a.id
        ORDER BY m.id
    ''')
    rows = cursor.fetchall()
    conn.close()
    print("Список миссий с именами агентов:")
    print("ID | Title | Difficulty | Status | Codename")
    print("-" * 50)
    for row in rows:
        codename = row['codename'] if row['codename'] else 'None'
        print(f"{row['id']} | {row['title']} | {row['difficulty']} | {row['status']} | {codename}")

def get_missions_max_difficulty():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT m.id, m.title, m.difficulty, m.status, a.codename
        FROM missions m
        LEFT JOIN agents a ON m.assigned_agent = a.id
        WHERE m.difficulty = (SELECT MAX(difficulty) FROM missions)
    ''')
    rows = cursor.fetchall()
    conn.close()
    print("Миссии с максимальной сложностью и их исполнители:")
    print("ID | Title | Difficulty | Status | Codename")
    print("-" * 50)
    for row in rows:
        codename = row['codename'] if row['codename'] else 'None'
        print(f"{row['id']} | {row['title']} | {row['difficulty']} | {row['status']} | {codename}")

def update_mission_status(mission_id: int, new_status: str) -> bool:
    if new_status not in ['планируется', 'в процессе', 'провалена', 'успешна']:
        print("Ошибка: Неверный статус.")
        return False
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE missions SET status = ? WHERE id = ?', (new_status, mission_id))
    if cursor.rowcount == 0:
        print("Ошибка: Миссия не найдена.")
        conn.close()
        return False
    conn.commit()
    conn.close()
    print(f"Статус миссии {mission_id} изменен на '{new_status}'.")
    return True

def promote_agent_rank(agent_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE agents SET rank = rank + 1 WHERE id = ?', (agent_id,))
    if cursor.rowcount == 0:
        print("Ошибка: Агент не найден.")
        conn.close()
        return
    conn.commit()
    conn.close()
    print(f"Ранг агента {agent_id} повышен.")

def assign_mission_to_agent(mission_id: int, agent_id: int) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT alive FROM agents WHERE id = ?', (agent_id,))
    agent = cursor.fetchone()
    if not agent or agent['alive'] == 0:
        print("Ошибка: Нельзя назначить миссию погибшему агенту.")
        conn.close()
        return False
    cursor.execute('UPDATE missions SET assigned_agent = ? WHERE id = ?', (agent_id, mission_id))
    if cursor.rowcount == 0:
        print("Ошибка: Миссия не найдена.")
        conn.close()
        return False
    conn.commit()
    conn.close()
    print(f"Миссия {mission_id} назначена агенту {agent_id}.")
    return True

def mark_agent_dead(agent_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE agents SET alive = 0 WHERE id = ?', (agent_id,))
    if cursor.rowcount == 0:
        print("Ошибка: Агент не найден.")
        conn.close()
        return
    conn.commit()
    conn.close()
    print(f"Агент {agent_id} помечен как погибший. Его миссии удалены (CASCADE).")

def delete_failed_missions_older_difficulty(difficulty_threshold: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM missions WHERE status = "провалена" AND difficulty < ?', (difficulty_threshold,))
    deleted_count = cursor.rowcount
    conn.commit()
    conn.close()
    print(f"Удалено {deleted_count} проваленных миссий со сложностью < {difficulty_threshold}.")

def count_missions_per_agent():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT a.codename, COUNT(m.id) as mission_count
        FROM agents a
        LEFT JOIN missions m ON a.id = m.assigned_agent
        GROUP BY a.id, a.codename
    ''')
    rows = cursor.fetchall()
    conn.close()
    print("Количество миссий у каждого агента:")
    print("кодовое имя | количество миссии")
    print("-" * 30)
    for row in rows:
        print(f"{row['codename']} | {row['mission_count']}")

def get_agents_with_at_least_3_missions():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT a.codename, COUNT(m.id) as mission_count
        FROM agents a
        LEFT JOIN missions m ON a.id = m.assigned_agent
        GROUP BY a.id, a.codename
        HAVING mission_count >= 3
    ''')
    rows = cursor.fetchall()
    conn.close()
    print("Агенты с не менее 3 миссиями:")
    print("кодовое имя | количество миссии")
    print("-" * 30)
    for row in rows:
        print(f"{row['codename']} | {row['mission_count']}")

def get_agent_highest_success_rate():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT a.codename,
               COUNT(m.id) as total_missions,
               SUM(CASE WHEN m.status = 'успешна' THEN 1 ELSE 0 END) as success_count,
               CASE WHEN COUNT(m.id) = 0 THEN 0 ELSE
               ROUND(100.0 * SUM(CASE WHEN m.status = 'успешна' THEN 1 ELSE 0 END) / COUNT(m.id), 2)
               END as success_rate
        FROM agents a
        LEFT JOIN missions m ON a.id = m.assigned_agent
        GROUP BY a.id, a.codename
        ORDER BY success_rate DESC
        LIMIT 1
    ''')
    row = cursor.fetchone()
    conn.close()
    if row:
        print(f"Агент с наибольшим процентом успеха: {row['codename']} ({row['success_rate']}%)")
    else:
        print("Нет агентов с миссиями.")

def print_success_report():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT a.codename,
               COUNT(m.id) as total_missions,
               SUM(CASE WHEN m.status = 'успешна' THEN 1 ELSE 0 END) as success_count,
               SUM(CASE WHEN m.status = 'провалена' THEN 1 ELSE 0 END) as failed_count,
               CASE WHEN COUNT(m.id) = 0 THEN 0 ELSE
               ROUND(100.0 * SUM(CASE WHEN m.status = 'успешна' THEN 1 ELSE 0 END) / COUNT(m.id), 2)
               END as success_rate
        FROM agents a
        LEFT JOIN missions m ON a.id = m.assigned_agent
        GROUP BY a.id, a.codename
    ''')
    rows = cursor.fetchall()
    conn.close()
    print("Таблица-отчёт:")
    print("кодовое имя | всего миссий | успешных | проваленных | процент успеха")
    print("-" * 60)
    for row in rows:
        print(f"{row['codename']} | {row['total_missions']} | {row['success_count']} | {row['failed_count']} | {row['success_rate']}%")

def get_agents_less_success_than_failed():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT a.codename
        FROM agents a
        LEFT JOIN missions m ON a.id = m.assigned_agent
        GROUP BY a.id, a.codename
        HAVING SUM(CASE WHEN m.status = 'успешна' THEN 1 ELSE 0 END) < SUM(CASE WHEN m.status = 'провалена' THEN 1 ELSE 0 END)
    ''')
    rows = cursor.fetchall()
    conn.close()
    print("Агенты, у которых успешных миссий меньше, чем проваленных:")
    for row in rows:
        print(row['codename'])

def cli_menu():
    create_tables()
    add_sample_data()
    
    role = input("Выберите роль (admin/operator): ").strip().lower()
    if role not in ['admin', 'operator']:
        print("Неверная роль. Выход.")
        return
    
    while True:
        if role == 'admin':
            print("\n=== МЕНЮ АДМИНА ===")
            print("1. Добавить агента")
            print("2. Удалить агента (пометить как погибшего)")
            print("3. Изменить ранг агента")
            print("4. Аналитика (все)")
            print("5. Просмотр всех агентов")
            print("6. Просмотр всех миссий")
            print("0. Выход")
            choice = input("Выбор: ").strip()
            
            if choice == '1':
                codename = input("Позывной: ")
                rank = int(input("Ранг: "))
                skill = input("Навык: ")
                add_agent(codename, rank, skill)
            elif choice == '2':
                agent_id = int(input("ID агента: "))
                mark_agent_dead(agent_id)
            elif choice == '3':
                agent_id = int(input("ID агента: "))
                promote_agent_rank(agent_id)
            elif choice == '4':
                count_missions_per_agent()
                get_agents_with_at_least_3_missions()
                get_agent_highest_success_rate()
                print_success_report()
                get_agents_less_success_than_failed()
            elif choice == '5':
                get_all_agents_sorted_by_rank()
            elif choice == '6':
                get_missions_with_agents()
            elif choice == '0':
                break
            else:
                print("Неверный выбор.")
        
        elif role == 'operator':
            print("\n=== МЕНЮ ОПЕРАТОРА ===")
            print("1. Добавить миссию")
            print("2. Изменить статус миссии")
            print("3. Назначить миссию агенту")
            print("4. Просмотр всех агентов")
            print("5. Просмотр всех миссий")
            print("6. Удалить проваленные миссии (по сложности)")
            print("0. Выход")
            choice = input("Выбор: ").strip()
            
            if choice == '1':
                title = input("Название: ")
                difficulty = int(input("Сложность (1-10): "))
                status = input("Статус (планируется/в процессе/провалена/успешна): ")
                assigned_agent_id = input("ID агента (пусто - без): ").strip()
                assigned_agent_id = int(assigned_agent_id) if assigned_agent_id else None
                add_mission(title, difficulty, status, assigned_agent_id)
            elif choice == '2':
                mission_id = int(input("ID миссии: "))
                new_status = input("Новый статус: ")
                update_mission_status(mission_id, new_status)
            elif choice == '3':
                mission_id = int(input("ID миссии: "))
                agent_id = int(input("ID агента: "))
                assign_mission_to_agent(mission_id, agent_id)
            elif choice == '4':
                get_all_agents_sorted_by_rank()
            elif choice == '5':
                get_missions_with_agents()
            elif choice == '6':
                difficulty_threshold = int(input("Порог сложности: "))
                delete_failed_missions_older_difficulty(difficulty_threshold)
            elif choice == '0':
                break
            else:
                print("Неверный выбор.")

def add_sample_data():
    agents_data = [
        ('Тень', 5, 'Скрытность'),
        ('Орёл', 7, 'Разведка'),
        ('Призрак', 3, 'Взлом'),
        ('Гадюка', 8, 'Бой'),
        ('Ворон', 4, 'Интеллект'),
        ('Лиса', 6, 'Саботаж')
    ]
    conn = get_connection()
    cursor = conn.cursor()
    for codename, rank, skill in agents_data:
        try:
            cursor.execute('INSERT INTO agents (codename, rank, skill) VALUES (?, ?, ?)', (codename, rank, skill))
        except sqlite3.IntegrityError:
            pass
    conn.commit()
    
    missions_data = [
        ('Проникнуть в ШТАБ', 8, 'планируется', 1),
        ('Саботаж Завода', 6, 'в процессе', 2),
        ('Извлечь Данные', 9, 'успешна', 3),
        ('Убить Исполнителя', 10, 'провалена', 4),
        ('Нарушить Поставки', 5, 'успешна', 5),
        ('Взломать Сеть', 7, 'планируется', 6),
        ('Установить Бомбу', 4, 'провалена', 1),
        ('Спасение Союзника', 3, 'успешна', 2),
        ('Украсть Прототип', 9, 'в процессе', 3),
        ('Разведка Базы', 2, 'успешна', 4)
    ]
    for title, difficulty, status, agent_id in missions_data:
        try:
            cursor.execute('INSERT INTO missions (title, difficulty, status, assigned_agent) VALUES (?, ?, ?, ?)',
                           (title, difficulty, status, agent_id))
        except sqlite3.IntegrityError:
            pass
    conn.commit()
    conn.close()
    print("Тестовые данные добавлены.")

if __name__ == "__main__":
    cli_menu()