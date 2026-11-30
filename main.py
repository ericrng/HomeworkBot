import discord
import os
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv
from db import connect_db, \
    update_singular_by_many, \
    get_data, insert_data, delete_data, cur, real_dict_cur
from helper import get_settings, auto_sync_function, insert_periods, \
                    embed_lim_check, whitelist_check, check_add_hw_parameter, dynamic_insert_delete
from interactive import Settings, HelpMenu, FeatureMenu, timer, db_cache, super_timer
from cache import Cache
from datetime import datetime as dt
from typing import Optional

connect_db()
load_dotenv()
intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)
bot = commands.Bot(command_prefix="/", intents=intents)
tree = app_commands.CommandTree(client)
database_cache = Cache(data={}, timestamp={}, ttl=600, max_size=512)
timer_cache = Cache(data={}, timestamp={}, ttl=600, max_size=512)
WHITELIST = int(os.getenv("AUTHORIZED_USER"))
DISCORD_TOKEN = str(os.getenv("DISCORD_TOKEN"))


@client.event
async def on_ready():
    print(f"We have logged in as {client.user}!")
    await tree.sync()
    print("We have synced commands!")
    # To initialize the task.
    if not timer.is_running():
        timer.start(client)
    if not db_cache.is_running():
        db_cache.start(client, database_cache)
    if not super_timer.is_running():
        super_timer.start(client)


# Allows for owner to set parameters for periods.
@tree.command(name="insert_class_periods", description="Inserts valid class periods.")
@app_commands.describe(start="When does the school day begin?", end="When does the school day end?")
async def insert_class_periods(interaction, start: int, end: int):
    if whitelist_check(WHITELIST, interaction.user.id):
        if insert_periods(start, end):
            database_cache.delete("periods")
            await interaction.response.send_message(content=f"Successfully inserted periods {start} to {end}!", ephemeral=True)
        else:
            await interaction.response.send_message(content="End period must be greater than start period and start period cannot be less than 1.", ephemeral=True)
    else:
        await interaction.response.send_message(content="You do not have permission to use this command.", ephemeral=True)


@tree.command(name="show_class_periods", description="Gives you a list of all valid class periods.")
async def show_class_periods(interaction):
    periods = database_cache.get("periods")
    if database_cache.get("periods") is None:
        periods = get_data(real_dict_cur, "valid_periods", (None,), (None,), (None,), "all")
        database_cache.add("periods", periods)
    embed_list = []
    embed = discord.Embed(title="All class periods:", color=discord.Color.green())
    await interaction.response.defer(ephemeral=get_settings(interaction.user.id)[2])
    if not periods:
        await interaction.response.send_message(embed=embed, ephemeral=get_settings(interaction.user.id)[2])
    index = 0
    for period in periods:
        embed.add_field(name=f"Period {period["class_period"]}", value="\u200b", inline=False)
        if embed_lim_check(25, index, periods):
            embed_list.append(embed)
            embed = discord.Embed(title="", color=discord.Color.green())
        index += 1
    for embed in embed_list:
        await interaction.followup.send(embed=embed, ephemeral=get_settings(interaction.user.id)[2])


@tree.command(name="insert_class_names", description="Insert valid class names.")
@app_commands.describe(class_name="What is the name of the class?")
async def insert_class_name(interaction, class_name: str):
    database_cache.delete("class_names")
    msg = dynamic_insert_delete(whitelist_check(WHITELIST, interaction.user.id), "insert", "valid_names", "class_name", class_name)
    await interaction.response.send_message(content=msg, ephemeral=True)


@tree.command(name="show_class_names", description="Gives you a list of all valid class names.")
async def show_class_names(interaction):
    class_names = database_cache.get("class_names")
    if class_names is None:
        class_names = get_data(real_dict_cur, "valid_names", (None,), (None,), (None,), "all")
        database_cache.add("class_names", class_names)
    embed_list = []
    embed = discord.Embed(title="All class names:", color=discord.Color.red())
    await interaction.response.defer(ephemeral=get_settings(interaction.user.id)[2])
    if not class_names:
        await interaction.response.send_message(embed=embed)
    index = 0
    for class_name in class_names:
        embed.add_field(name=f"{class_name["class_name"]}", value=f"ID:{class_name["class_name_id"]}", inline=False)
        if embed_lim_check(25, index, class_names):
            embed_list.append(embed)
            embed = discord.Embed(title="", color=discord.Color.red())
        index += 1
    for embed in embed_list:
        await interaction.followup.send(embed=embed, ephemeral=get_settings(interaction.user.id)[2])


@tree.command(name="insert_teacher_names", description="Insert valid teacher names.")
@app_commands.describe(teacher_name="What is the name of the teacher?")
async def insert_teacher_name(interaction, teacher_name: str):
    database_cache.delete("teacher_names")
    msg = dynamic_insert_delete(whitelist_check(WHITELIST, interaction.user.id), "insert", "valid_teachers", "class_teacher", teacher_name)
    await interaction.response.send_message(content=msg, ephemeral=True)


@tree.command(name="show_teacher_names", description="Gives you a list of all valid teacher names.")
async def show_teacher_names(interaction):
    teacher_names = database_cache.get("teacher_names")
    if teacher_names is None:
        teacher_names = get_data(real_dict_cur, "valid_teachers", (None,), (None,), (None,), "all")
        database_cache.add("teacher_names", teacher_names)
    embed_list = []
    embed = discord.Embed(title="All teacher names:", color=discord.Color.blue())
    await interaction.response.defer(ephemeral=get_settings(interaction.user.id)[2])
    if not teacher_names:
        await interaction.response.send_message(embed=embed, ephemeral=get_settings(interaction.user.id)[2])
    index = 0
    for teacher_name in teacher_names:
        embed.add_field(name=f"{teacher_name["class_teacher"]}", value=f"ID:{teacher_name["class_teacher_id"]}", inline=False)
        if embed_lim_check(25, index, teacher_names):
            embed_list.append(embed)
            embed = discord.Embed(title="", color=discord.Color.blue())
        index += 1
    for embed in embed_list:
        await interaction.followup.send(embed=embed, ephemeral=get_settings(interaction.user.id)[2])


@tree.command(name="remove_teacher_names", description="Remove valid teacher names.")
@app_commands.describe(teacher_name="What is the name of the teacher?")
async def remove_teacher_name(interaction, teacher_name: str):
    database_cache.delete("teacher_names")
    msg = dynamic_insert_delete(whitelist_check(WHITELIST, interaction.user.id), "delete", "valid_teachers", "class_teacher", teacher_name)
    await interaction.response.send_message(content=msg, ephemeral=True)


@tree.command(name="remove_class_names", description="Remove valid class names.")
@app_commands.describe(class_name="What is the name of the class?")
async def remove_class_name(interaction, class_name: str):
    database_cache.delete("class_names")
    msg = dynamic_insert_delete(whitelist_check(WHITELIST, interaction.user.id), "delete", "valid_names", "class_name", class_name)
    await interaction.response.send_message(content=msg, ephemeral=True)


@tree.command(name="remove_periods", description="Remove valid periods.")
@app_commands.describe(period="What is the name of this period?")
async def remove_periods(interaction, period: int):
    database_cache.delete("periods")
    msg = dynamic_insert_delete(whitelist_check(WHITELIST, interaction.user.id), "delete", "valid_periods", "class_period", period)
    await interaction.response.send_message(content=msg, ephemeral=True)


@tree.command(name="add_homework", description="Adds a homework to your to-do list!")
@app_commands.describe(homework_name="What is the name of the homework?", class_name="What class is this homework from?", class_teacher="Who is the teacher of this class?", period="What period is this homework from?")
async def add_homework(interaction, homework_name: str, class_name: str, class_teacher: str, period: int, due_date: str):
    data_columns = ("user_id", "homework_name", "class_name", "class_teacher", "class_period", "due_date")
    value_columns = (interaction.user.id, homework_name, class_name, class_teacher, period, due_date)
    msg, status = check_add_hw_parameter((period,), (class_name,), (class_teacher,), due_date, data_columns, value_columns)
    if status:
        insert_data(cur, "homework_data", data_columns, value_columns)
        # Auto-Sync Feature
        for users in get_data(cur, "user_data", ("user_id",), (period, class_teacher, class_name), ("class_period", "class_teacher", "class_name"), "all"):
            # Indexing makes this harder to read.
            if users[0] != interaction.user.id:
                database_cache.delete(key=(str(users[0]) + ".homework"))
                auto_sync_function(get_settings(users[0])[0], ("user_id", "homework_name", "class_name", "class_teacher", "class_period", "due_date"), (users[0], homework_name, class_name, class_teacher, period, due_date))
    await interaction.response.send_message(content=msg, ephemeral=True)


@tree.command(name="show_homework", description="Shows you your to-do list!")
async def show_homework(interaction):
    formatted_user_id = str(interaction.user.id) + ".homework"
    homework_list = database_cache.get(formatted_user_id)
    if homework_list is None:
        homework_list = get_data(real_dict_cur, "homework_data", (None,), (interaction.user.id,), ("user_id",), "all")
        database_cache.add(formatted_user_id, homework_list)
    embed_list = []
    embed = discord.Embed(title="All Homework Details:", color=discord.Color.yellow())
    # Checks if any homeworks exist.
    await interaction.response.defer(ephemeral=get_settings(interaction.user.id)[2])
    if not homework_list:
        await interaction.followup.send(embed=embed, ephemeral=get_settings(interaction.user.id)[2])
        return
    index = 0
    for homework in homework_list:
        emoji = "❌" if homework["homework_status"] is False else "✅"
        embed.add_field(name=f"{index+1}. Homework Name:", value=f"{homework["homework_name"]}")
        embed.add_field(name="Class Name:", value=f"{homework["class_name"]}")
        embed.add_field(name="Class Teacher:", value=f"{homework["class_teacher"]}")
        embed.add_field(name="Class Period:", value=f"{homework["class_period"]}")
        embed.add_field(name="Due Date:", value=f"{homework["due_date"]}")
        embed.add_field(name="Homework Status:", value=f"{emoji}")
        embed.add_field(name="\u200b", value="_", inline=False)
        if embed_lim_check(3, index, homework_list):
            embed_list.append(embed)
            embed = discord.Embed(title="", color=discord.Color.yellow())
        index += 1
    # Sends the list of embeds.
    for embeds in embed_list:
        await interaction.followup.send(embed=embeds, ephemeral=get_settings(interaction.user.id)[2])


@tree.command(name="remove_homework", description="Removes a homework from your to-do list!")
@app_commands.describe(homework_name="What is the name of the homework?", class_name="What class is this homework from?", class_teacher="Who is the teacher of this class?", period="What period is this homework from?")
async def remove_homework(interaction, homework_name: str, class_name: str, class_teacher: str, period: int, due_date: str):
    data_columns = ("user_id", "homework_name", "class_name", "class_teacher", "class_period", "due_date")
    value_columns = (interaction.user.id, homework_name, class_name, class_teacher, period, due_date)
    if not get_data(cur, "homework_data", data_columns, value_columns, data_columns, "many"):
        await interaction.response.send_message(content="This homework does not exist!", ephemeral=True)
    else:
        database_cache.delete(str(interaction.user.id) + ".homework")
        delete_data(cur, "homework_data", data_columns, value_columns)
        await interaction.response.send_message(content="Successfully deleted homework!", ephemeral=True)


@tree.command(name="change_homework_status", description="Changes the status of a homework.")
@app_commands.describe(homework_name="What is the name of the homework?", class_name="What class is this homework from?", class_teacher="Who is the teacher of this class?", period="What period is this homework from?")
async def change_homework_status(interaction, homework_name: str, class_name: str, class_teacher: str, period: int, due_date: str):
    data_columns = ("user_id", "homework_name", "class_name", "class_teacher", "class_period", "due_date")
    value_columns = (interaction.user.id, homework_name, class_name, class_teacher, period, due_date)
    # Gets whatever is in data_columns that is equal to value_columns, otherwise returns list.
    if not get_data(cur, "homework_data", data_columns, value_columns, data_columns, "many"):
        await interaction.response.send_message(content="This homework does not exist!", ephemeral=True)
    else:
        # Checks the current status of homework_status
        current_status = get_data(cur, "homework_data", ("homework_status",), value_columns, data_columns, "one")
        # Updates value_columns to pass along to update_singular_by_many to update homework_status
        value_columns = (not current_status[0], interaction.user.id, homework_name, class_name, class_teacher, period, due_date)
        update_singular_by_many("homework_data", data_columns, value_columns, "homework_status")
        database_cache.delete(str(interaction.user.id) + ".homework")
        await interaction.response.send_message(content="Successfully updated homework!", ephemeral=True)


# Shows settings in an embed.
@tree.command(name="settings", description="Provides your settings information on HomeworkBot!")
async def settings(interaction):
    embed = discord.Embed(title="User Settings:", color=discord.Color.orange())
    auto_sync, auto_delete, visible_homework, auto_dm, insertion_mode = get_settings(interaction.user.id)
    embed.add_field(name="Auto-Sync:", value=auto_sync, inline=False)
    embed.add_field(name="Auto-Delete:", value=auto_delete, inline=False)
    embed.add_field(name="Visible Homework:", value=visible_homework, inline=False)
    embed.add_field(name="Auto-DM:", value=auto_dm, inline=False)
    embed.add_field(name="ID Insertion", value=insertion_mode, inline=False)
    await interaction.response.send_message(embed=embed, ephemeral=get_settings(interaction.user.id)[2])


# Outputs buttons to click to change settings.
@tree.command(name="change_settings", description="Changes your settings information on HomeworkBot!")
async def change_settings(interaction):
    await interaction.response.send_message(content="Click to Change Settings:", view=Settings(), ephemeral=True)


@tree.command(name="insert_into_schedule", description="Inserts part of your schedule into HomeworkBot! (Necessary for Auto-Sync)")
@app_commands.describe(class_period="What period is this?", class_teacher="What teacher is this?", class_name="What class is this?")
async def insert_schedule(interaction, class_period: int, class_teacher: str, class_name: str):
    if class_period < 1:
        await interaction.response.send_message(content="You can't have a period less than one!", ephemeral=True)
    all_periods = get_data(cur, "valid_periods", (None,), (None,), (None,), "all")
    all_class_names = get_data(cur, "valid_names", ("class_name",), (None,), (None,), "all")
    all_teachers = get_data(cur, "valid_teachers", ("class_teacher",), (None,), (None,), "all")
    if (class_period,) in all_periods and (class_teacher,) in all_teachers and (class_name,) in all_class_names:
        # Checks if something has already been set in the schedule.
        if get_data(cur, "user_data", ("user_id", "class_period"), (interaction.user.id, class_period), ("user_id", "class_period"), "many"):
            await interaction.response.send_message("You cannot have two classes in the same period!", ephemeral=True)
        # Cannot have more than one instance of the same teacher and class or auto sync will add multiple homeworks at once.
        elif get_data(cur, "user_data", ("user_id", "class_teacher", "class_name"), (interaction.user.id, class_teacher, class_name), ("user_id", "class_teacher", "class_name"), "many"):
            await interaction.response.send_message(content="You can't have the same teacher and same class!", ephemeral=True)
        else:
            database_cache.delete(str(interaction.user.id) + ".schedule")
            insert_data(cur, "user_data", ("user_id", "class_period", "class_teacher", "class_name"), (interaction.user.id, class_period, class_teacher, class_name))
            await interaction.response.send_message(content="Successfully inserted into schedule!", ephemeral=True)
    else:
        await interaction.response.send_message(content="Invalid parameters!", ephemeral=True)


@tree.command(name="show_schedule", description="Shows your schedule on HomeworkBot!")
async def show_schedule(interaction):
    embed = discord.Embed(title="Schedule:", color=discord.Color.green())
    # Much more complex to cache.
    for period in get_data(cur, "valid_periods", ("class_period",), (None,), (None,), "all"):
        if get_data(cur, "user_data", ("user_id",), (interaction.user.id, period[0]),("user_id", "class_period"), "all"):
            output = get_data(cur, "user_data", ("class_period", "class_teacher", "class_name"), (interaction.user.id, period[0]), ("user_id", "class_period"), "one")
            class_period, class_teacher, class_name = output
            embed.add_field(name="Period:", value=class_period, inline=True)
            embed.add_field(name="Teacher:", value=class_teacher, inline=True)
            embed.add_field(name="Class:", value=class_name, inline=True)
    await interaction.response.send_message(embed=embed, ephemeral=get_settings(interaction.user.id)[2])


@tree.command(name="remove_from_schedule", description="Remove your schedule from HomeworkBot!")
@app_commands.describe(class_period="What period do you want to remove?")
async def remove_schedule(interaction, class_period: int):
    if class_period < 1:
        await interaction.response.send_message(content="You can't have a period less than one!", ephemeral=True)
    if (class_period,) > get_data(cur, "valid_periods", ("class_period",), (None,), (None,), "all")[-1]:
        await interaction.response.send_message(content="You can't have a period after the day ends!", ephemeral=True)
    if (class_period,) in get_data(cur, "valid_periods", ("class_period",), (None,), (None,), "all"):
        if get_data(cur, "user_data", ("user_id",), (interaction.user.id, class_period), ("user_id", "class_period"), "all"):
            database_cache.delete(str(interaction.user.id) + ".schedule")
            delete_data(cur, "user_data", ("user_id", "class_period"), (interaction.user.id, class_period))
            await interaction.response.send_message(content=f"Successfully deleted period {class_period}!", ephemeral=True)
        else:
            await interaction.response.send_message(content="You can't delete in your schedule where it doesn't exist!", ephemeral=True)
    else:
        await interaction.response.send_message(content="Invalid parameters!", ephemeral=True)


@tree.command(name="help", description="Provides information on commands!")
async def get_help(interaction):
    await interaction.response.send_message(view=HelpMenu(), ephemeral=True)


@tree.command(name="features", description="Provides information on settings!")
async def get_features(interaction):
    await interaction.response.send_message(view=FeatureMenu(), ephemeral=True)


@tree.command(name="set_timer", description="Allows you to set a timer and DMs you!")
@app_commands.describe(time="What time of day do you want to set? (Use hh:mm format and 24 hr time)", date="What date do you want to set? (Use m/d/yyyy format)")
async def set_timer(interaction, time: str, date: Optional[str]):
    # Handles if date is not entered.
    if date is not None:
        try:
            formatted_time = dt.strptime(date, "%m/%d/%Y")
        except ValueError:
            formatted_time = dt.now()
    # If the date is not parsed, sets to today's date.
    else:
        formatted_time = dt.now()
    # Attempts to format time entered.
    try:
        formatted_day_time = dt.strptime(time, "%H:%M")
    # Rejects invalid data.
    except ValueError:
        await interaction.response.send_message(content="Invalid time format!")
        return
    # Reformats inputs to allow for easier comparison.
    real_time = dt.combine(formatted_time.date(), formatted_day_time.time())
    if real_time > dt.now():
        insert_data(cur, "timer", ("user_id", "formatted_date", "day_time"), (interaction.user.id, real_time.date(), real_time.time()))
        # To ensure that data values are updated when using /show_timers.
        timer_cache.add(str(interaction.user.id) + ".update", True)
        await interaction.response.send_message(content=f"Successfully set a timer for {real_time.time()} on {real_time.date()}!", ephemeral=get_settings(interaction.user.id)[2])
    else:
        await interaction.response.send_message(content="You cannot set a date in the past!", ephemeral=get_settings(interaction.user.id)[2])


@tree.command(name="show_timers", description="Shows your active timers!")
async def show_timers(interaction):
    database_key = str(interaction.user.id) + ".timers"
    update_key = str(interaction.user.id) + ".update"
    user_timer = timer_cache.get(database_key)
    embed = discord.Embed(title="Active Timers", color=discord.Color.blurple())
    if user_timer is None or timer_cache.get(update_key):
        user_data = get_data(real_dict_cur, "timer", ("formatted_date", "day_time"), (interaction.user.id,),("user_id",), "all")
        timer_cache.add(database_key, user_data)
        timer_cache.delete(update_key)
    if timer_cache.get(database_key):
        for index, data in enumerate(timer_cache.get(database_key)):
            real_time = dt.combine(dt.strptime(data["formatted_date"], "%Y-%m-%d").date(), dt.strptime(data["day_time"], "%H:%M:%S").time())
            embed.add_field(name=f"{index+1}.", value=real_time, inline=False)
    else:
        pass
    await interaction.response.send_message(embed=embed, ephemeral=get_settings(interaction.user.id)[2])


@tree.command(name="deactivate_timer", description="Deactivates a timer!")
@app_commands.describe(time="What time was the timer set to? (Use hh:mm format and 24 hr time)", date="What day was the timer set to? (Use m/d/yyyy format and 24 hr time)")
async def deactivate_timer(interaction, time: str, date: Optional[str]):
    user_data = get_data(real_dict_cur, "timer", ("formatted_date", "day_time"), (interaction.user.id,), ("user_id",),"all")
    if date is not None:
        try:
            formatted_time = dt.strptime(date, "%m/%d/%Y")
        except ValueError:
            await interaction.response.send_messgae(content="Invalid date format!")
            return
    else:
        formatted_time = dt.now().date()
    try:
        formatted_day_time = dt.strptime(time, "%H:%M").time()
    except ValueError:
        await interaction.response.send_message(content="Invalid time format!")
        return
    print(formatted_time, formatted_day_time)
    print(get_data(cur, "timer", ("user_id", "formatted_date", "day_time"), (interaction.user.id, formatted_time, formatted_day_time), ("user_id", "formatted_date", "day_time"), "one"))
    if get_data(cur, "timer", ("user_id", "formatted_date", "day_time"), (interaction.user.id, formatted_time, formatted_day_time), ("user_id", "formatted_date", "day_time"), "one"):
        delete_data(cur, "timer", ("user_id", "formatted_date", "day_time"), (interaction.user.id, formatted_time, formatted_day_time))
        await interaction.response.send_message(content=f"Successfully deactivated timer for {formatted_time} at {formatted_day_time}!", ephemeral=True)
    else:
        await interaction.response.send_message(content="Timer does not exist!", ephemeral=True)

client.run(DISCORD_TOKEN)