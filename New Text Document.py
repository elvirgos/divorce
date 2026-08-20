import json  
import os  
import discord  
from discord.ext import commands  
from dotenv import load_dotenv

load_dotenv()
#
WISHLIST_FILE = "divorce_wishlist.json"  
SERVER_ID = int(os.getenv('DISCORD_SERVER_ID', 0))  
CHANNEL_ID = int(os.getenv('DISCORD_CHANNEL_ID', 0))  
TOKEN = os.getenv('DISCORD_TOKEN')

if not TOKEN:  
    print("ERROR: DISCORD_TOKEN not found in .env")  
    exit(1)

class DivorceSelfBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix='!', self_bot=True)
        self.wishlist = self.load_wishlist()

    def load_wishlist(self):
        if os.path.exists(WISHLIST_FILE):
            with open(WISHLIST_FILE, 'r') as f:
                data = json.load(f)
                # Migrate old string format to new dictionary format
                for user_id in data:
                    if isinstance(data[user_id], str):
                        # Old format: user_id -> "character"
                        character = data[user_id]
                        # Convert to new format: user_id -> {"name": display_name, "character": character}
                        data[user_id] = {"name": f"User{user_id[-4:]}", "character": character}
                return data
        return {}

    def save_wishlist(self):
        with open(WISHLIST_FILE, 'w') as f:
            json.dump(self.wishlist, f, indent=4)

    async def on_ready(self):
        print(f'Logged in as {self.user}')
        if SERVER_ID:
            print(f"Monitoring server: {SERVER_ID}")

    async def on_message(self, message):
        # Only process in the monitored server
        if not (message.guild and message.guild.id == SERVER_ID):
            return
        
        # Auto-respond "y" to Mudae divorce confirmations
        if message.author.id == 432610292342587392:  # Mudae bot ID
            if "do you want to force the divorce?" in message.content.lower():
                await message.channel.send("y")
                print(f"Auto-responded to divorce confirmation")
                return
        
        # Auto-trigger divorce when bot is mentioned with "divorce" keyword
        if self.user.mentioned_in(message) and "divorce" in message.content.lower():
            # Extract character name from the message (everything after "divorce")
            content_lower = message.content.lower()
            divorce_index = content_lower.find("divorce")
            if divorce_index != -1:
                character_name = message.content[divorce_index + 7:].strip()
                
                if character_name:  # User specified a character
                    user_id = str(message.author.id)
                    # Check if this character is in the wishlist for this user
                    if user_id in self.wishlist:
                        wishlist_entry = self.wishlist[user_id]
                        # Handle both old string format and new dict format
                        char_to_divorce = wishlist_entry['character'] if isinstance(wishlist_entry, dict) else wishlist_entry
                        if character_name.lower() == char_to_divorce.lower():
                            await message.channel.send(f"$forcedivorce {char_to_divorce}")
                            print(f"Triggered divorce for {message.author} -> {char_to_divorce}")
                        else:
                            await message.channel.send(f"Character '{character_name}' not found in your wishlist.")
                    else:
                        await message.channel.send(f"Character '{character_name}' not found in your wishlist.")
                else:  # No character specified
                    await message.channel.send("Who u wanna divorce?")
                    if self.wishlist:
                        output = "\n".join([f"{entry['name'] if isinstance(entry, dict) else f'User{uid[-4:]}'} -> {entry['character'] if isinstance(entry, dict) else entry}" for uid, entry in self.wishlist.items()])
                        await message.channel.send(f"**Available Characters:**\n{output}")
                    else:
                        await message.channel.send("Wishlist is empty.")
            return
        
        # Check for command prefix
        if not message.content.startswith(self.command_prefix):
            return
            
        args = message.content[len(self.command_prefix):].split()
        if not args:
            return
            
        command = args[0].lower()
        
        try:
            # Only bot account can use adddivorce and removedivorce
            if command in ["adddivorce", "removedivorce"]:
                if message.author.id != self.user.id:
                    await message.channel.send("Only mods accounts can use this command.")
                    return
            
            if command == "adddivorce" and len(args) >= 4:
                user_id = args[1]
                display_name = args[2]
                # Extract user ID from mention if provided (e.g., <@123456789>)
                if user_id.startswith('<@') and user_id.endswith('>'):
                    user_id = user_id[2:-1].replace('!', '')  # Remove <@ and >
                character = " ".join(args[3:])
                self.wishlist[user_id] = {"name": display_name, "character": character}
                self.save_wishlist()
                await message.channel.send(f"Added {display_name} -> {character} to divorce wishlist.")
                
            elif command == "wishlist":
                if self.wishlist:
                    output = "\n".join([f"{entry['name'] if isinstance(entry, dict) else f'User{uid[-4:]}'} -> {entry['character'] if isinstance(entry, dict) else entry}" for uid, entry in self.wishlist.items()])
                    await message.channel.send(f"**Divorce Wishlist:**\n{output}")
                else:
                    await message.channel.send("Wishlist is empty.")
                    
            elif command == "help":
                help_text = """
**Available Commands:**
`!editname <new_name>` - Edit your own display name
`!wishlist` - View all characters in the wishlist
`!help` - Show this help message
"""
                await message.channel.send(help_text)
                
            elif command == "removedivorce" and len(args) >= 2:
                user_id_or_name = " ".join(args[1:])
                user_id = user_id_or_name
                
                # Extract user ID from mention if provided (e.g., <@123456789>)
                if user_id.startswith('<@') and user_id.endswith('>'):
                    user_id = user_id[2:-1].replace('!', '')  # Remove <@ and >
                
                # Try to find by user_id first
                if user_id in self.wishlist:
                    del self.wishlist[user_id]
                    self.save_wishlist()
                    await message.channel.send(f"Removed {user_id} from wishlist.")
                else:
                    # Try to find by display name
                    found = False
                    for uid, entry in self.wishlist.items():
                        if isinstance(entry, dict) and entry['name'].lower() == user_id_or_name.lower():
                            del self.wishlist[uid]
                            self.save_wishlist()
                            await message.channel.send(f"Removed {entry['name']} from wishlist.")
                            found = True
                            break
                    if not found:
                        await message.channel.send(f"'{user_id_or_name}' not found in wishlist.")
                    
            elif command == "editname" and len(args) >= 2:
                # Users can edit their own name
                user_id = str(message.author.id)
                new_name = " ".join(args[1:])
                if user_id in self.wishlist:
                    entry = self.wishlist[user_id]
                    # Handle both old string format and new dict format
                    if isinstance(entry, dict):
                        old_name = entry['name']
                        entry['name'] = new_name
                    else:
                        old_name = f"User{user_id[-4:]}"
                        # Convert old format to new format
                        self.wishlist[user_id] = {"name": new_name, "character": entry}
                    self.save_wishlist()
                    await message.channel.send(f"Changed {old_name} to {new_name}.")
                else:
                    await message.channel.send(f"You are not in the wishlist yet.")
                    
        except Exception as e:
            await message.channel.send(f"Error: {e}")

bot = DivorceSelfBot()
bot.run(TOKEN)  