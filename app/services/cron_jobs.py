from app.core.database.sql_driver import get_sql_driver
from app.exceptions import (
    activity as activity_exceptions,
    user as user_exceptions,)
from app.models.user import DBUser
from datetime import datetime as std_datetime, timedelta
from app.models.user_activity_log import DBUserActivityLog
from app.models.org_user import DBOrgUser
from app.models.user_module_assignment import DBUserModuleAssignment

async def flag_users():
    sql_driver = await get_sql_driver()
    db_users = await DBUser.get_all_by(sql_driver, "type", "OrgUser", bypass_exc=True)
    current_datetime = std_datetime.utcnow()
    flagged_users=[]
    for record in db_users:
        user_id = record.id  
        query =    """
            SELECT created_at
            FROM user_activity_logs 
            WHERE user_id = :user_id and 
            deleted_at is null
            ORDER BY created_at ASC 
            LIMIT 1
            """
        values = {"user_id": user_id}
        db_activity = await sql_driver.execute(query,values)
        print(db_activity)
        if db_activity: 
            first_activity_date = db_activity
            db_activity = await DBUserActivityLog.get_all_by(sql_driver, "user_id", user_id, exc=activity_exceptions.NoActivityLogFoundException)
            db_org_user = await DBOrgUser.get_by(sql_driver, "user_id", user_id, exc=user_exceptions.UserNotFoundException)
            db_section_assignment = await DBUserModuleAssignment.get_all_by(sql_driver, "org_user_role_id", db_org_user.org_user_role_id)
            progress=0
            for record in db_activity:
                progress+=record.progress
            progress=progress//len(db_section_assignment) 
            print(progress)
            four_weeks_later = first_activity_date + timedelta(days=28)
            if current_datetime > four_weeks_later and progress != 100:
                flagged_users.append(user_id)
                query = """
                    UPDATE org_users 
                    SET is_flagged = TRUE 
                    WHERE user_id = :user_id
                    """
                values = {"user_id": user_id}
                await sql_driver.execute(query,values)
    print(flagged_users)


async def remove_logs():
    sql_driver = await get_sql_driver()
    three_months_ago = std_datetime.utcnow() - timedelta(days=90)

    delete_activity_logs_query = """
        DELETE FROM user_activity_logs 
        WHERE created_at < :threshold_date
        AND deleted_at IS NULL
    """
    delete_view_logs_query = """
        DELETE FROM view_logs 
        WHERE created_at < :threshold_date
        AND deleted_at IS NULL
    """

    values = {"threshold_date": three_months_ago}
    
    await sql_driver.execute(delete_activity_logs_query, values)
    await sql_driver.execute(delete_view_logs_query, values)
    
    print(f"Old logs deleted before: {three_months_ago.isoformat()}")