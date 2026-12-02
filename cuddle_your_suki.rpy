# Our persistent dictionary for this submod
default persistent._zom_cuddle_suki = {
    "natsuki_has_cuddled": False,
    "minutes_cuddled": 0.0,
    "kiss_count": 0,
}

init 100 python in zom_cuddle:

    import store
    import time
    import copy
    import datetime

    from store import persistent
    from store import jn_utils
    from store import jn_plugins
    from store import jn_outfits
    from store import jn_atmosphere
    from store import jn_random_music
    from store import jn_custom_music

    _CONFIG_VER = "0.3.0"

    # Errors
    _START_TIME_ERROR = (
        "(Cuddle Your Suki v{0}) Could not find a start time for this session, persistent has not been updated."
    )

    _BAD_DURATION_ERROR = (
        "(Cuddle Your Suki v{0}) BAD DURATION: {1}, persistent has not been updated."
    )

    _OUTFIT_RESTORE_ERROR = (
        "(Cuddle Your Suki v{0}) Could not restore Natsuki's outfit: {1}"
    )

    #######################
    # DEBUG VARIABLES     #
    #######################

    # If set to True, conditions will check debug variables instead of Persistent variables
    # Persistent will still be updated normally
    DEBUG_MODE = False

    DEBUG_HAS_CUDDLED = True

    DEBUG_MINUTES_CUDDLED = 65

    # If persistent variables will be logged after each cuddle session
    DEBUG_LOGGING = True

    #######################

    # Zorder Variables
    CUDDLE_ZORDER = 7

    _UI_ZORDER = 8

    class cuddle_manager:
        """
        Management class for cuddle variables
        """
        def __init__(self):
            self.last_outfit = None
            self.cuddle_start_time = None
            self.player_already_stayed = False

            self.kisses_this_session = 0
            self.consecutive_kisses_this_run = 0

        ##################################################
        #                                                #
        # Session Controllers                            #
        #                                                #
        ##################################################

        def session_start(self):
            """
            Starts the cuddle session by setting key variables
            """
            self.cuddle_start_time = time.time()
            self.kisses_this_session = 0
            self.consecutive_kisses_this_run = 0

            return

        def session_end(self):
            """
            Ends the cuddle session and updates persistent variables accordingly
            """
            self.player_already_stayed = False
            self.kisses_this_session = 0
            self.consecutive_kisses_this_run = 0

            # Sanity check #1
            # Skip updating persistent if we don't have a start time
            if self.cuddle_start_time is None:
                jn_utils.log(
                    _START_TIME_ERROR.format(_CONFIG_VER),
                    jn_utils.SEVERITY_ERR
                )

                return

            # Grabs the end time
            cuddle_end_time = time.time()

            # Calculates the duration of the cuddle session in minutes, and rounds to 2 decimal places
            cuddle_duration_minutes = round(((cuddle_end_time - self.cuddle_start_time)/60), 2)

            # Sanity check #2
            # Skip updating persistent if we have a negative cuddle time (somehow) or a cuddle time of over 24hrs
            if cuddle_duration_minutes <= 0 or cuddle_duration_minutes >= 1440:
                jn_utils.log(
                    _BAD_DURATION_ERROR.format(_CONFIG_VER, cuddle_duration_minutes),
                    jn_utils.SEVERITY_ERR
                )

                return

            # Adds the duration to the persistent variable
            persistent._zom_cuddle_suki["minutes_cuddled"] += cuddle_duration_minutes

            # Set our "has_cuddled" variable to true if it isn't already
            if not persistent._zom_cuddle_suki["natsuki_has_cuddled"]:
                persistent._zom_cuddle_suki["natsuki_has_cuddled"] = True

            has_cuddled = persistent._zom_cuddle_suki["natsuki_has_cuddled"]
            minutes_cuddled = persistent._zom_cuddle_suki["minutes_cuddled"]
            kiss_count = persistent._zom_cuddle_suki["kiss_count"]

            if DEBUG_LOGGING:
                jn_utils.log(
                    "Has Cuddled: {0}, Total Cuddled: {1}, Kiss Count {2}".format(has_cuddled, minutes_cuddled, kiss_count)
                )

            return

        ##################################################
        #                                                #
        # Outfit Controllers                             #
        #                                                #
        ##################################################

        def save_outfit(self):
            """
            Saves Natsuki's outfit so it can be restored after the cuddle session
            """
            self.last_outfit = copy.copy(jn_outfits.getOutfit(store.Natsuki.getOutfitName()))

            return

        def restore_outfit(self):
            """
            Restores Natsuki's outfit to the saved outfit
            """
            try:
                store.Natsuki.setOutfit(self.last_outfit)

            # If something weird happens, we log it and return
            except Exception as e:
                jn_utils.log(
                    _OUTFIT_RESTORE_ERROR.format(_CONFIG_VER, e),
                    jn_utils.SEVERITY_ERR
                )

            return

        @staticmethod
        def wear_cuddle_outfit():
            """
            Defines and sets our cuddle outfit for Natsuki
            """
            casual_clothes = jn_outfits.getOutfit("jn_casual_clothes")
            cuddle_outfit = copy.copy(casual_clothes)
            cuddle_outfit.hairstyle = jn_outfits.getWearable("jn_hair_wavy")
            cuddle_outfit.accessory = jn_outfits.getWearable("jn_accessory_hairband_red")

            store.Natsuki.setOutfit(outfit=cuddle_outfit, persist=False)

            return

        ##################################################
        #                                                #
        # Kiss Controllers                               #
        #                                                #
        ##################################################

        def kiss(self):
            """
            Updates persistent and local class variables for kissing Suki
            """

            persistent._zom_cuddle_suki["kiss_count"] += 1
            self.kisses_this_session += 1
            self.consecutive_kisses_this_run += 1

            return

        def end_kiss_run(self):
            """
            Resets the consecutive kiss counter
            """
            self.consecutive_kisses_this_run = 0

            return

    class cuddle_ui_manager:
        """
        Management class for handling the cuddle ui
        """
        def __init__(self):
            self.talk_enabled = False
            self.kiss_enabled = False
            self.consecutive_kiss = False

        def set_buttons_enabled(self, state):
            """
            Sets the enabled state of both buttons
            """
            self.talk_enabled = state
            self.kiss_enabled = state

        def set_talk_enabled(self, state):
            """
            Sets the enabled state of the talk button
            """
            self.talk_enabled = state

        def get_talk_enabled(self):
            """
            Gets the enabled state of the talk button
            """
            return self.talk_enabled

        def set_kiss_enabled(self, state):
            """
            Sets the enabled state of the kiss button
            """
            self.kiss_enabled = state

        def get_kiss_enabled(self):
            """
            Gets the enabled state of the talk button
            """
            return self.kiss_enabled

        def set_consecutive_kiss(self, state):
            """
            Sets if consecutive kiss is enabled, overwrites regular kiss button, but needs
            kiss_enabled to be true for the button to be clicked
            """
            self.consecutive_kiss = state

        def get_consecutive_kiss(self):
            """
            Gets if consecutive kiss is enabled, overwrites regular kiss button
            """
            return self.consecutive_kiss

        @staticmethod
        def show_ui():
            """
            Shows the cuddle ui buttons on screen
            """
            renpy.show_screen("zom_cuddle_ui")

        @staticmethod
        def hide_ui():
            """
            Hides the cuddle ui buttons from the screen
            """
            renpy.hide_screen("zom_cuddle_ui")

    SUKI = cuddle_manager()
    UI_MANAGER = cuddle_ui_manager()

    def weather_change():
        store.main_background.checkRedraw()
        jn_atmosphere.updateSky()

        return

    def random_music_change():
        if not jn_random_music.getRandomMusicPlayable():
            return

        available_custom_music = jn_utils.getAllDirectoryFiles(
            path=jn_custom_music.CUSTOM_MUSIC_DIRECTORY,
            extension_list=jn_utils.getSupportedMusicFileExtensions()
        )

        if len(available_custom_music) < 2:
            return

        music_title = random.choice(filter(lambda track: (jn_custom_music._now_playing not in track), available_custom_music))[0]

        renpy.play(filename=jn_custom_music.getMusicFileRelativePath(file_name=music_title, is_custom=True), channel="music", fadein=2)
        jn_custom_music._now_playing = music_title
        renpy.notify("Now playing: {0}".format(jn_custom_music._now_playing.split(".")[0]))

        jn_custom_music._last_music_option = jn_custom_music.JNMusicOptionTypes.random

        return

    #######################
    # Time Checks         #
    #######################

    last_cuddle_minute_check = datetime.datetime.now()
    last_cuddle_hour_check = last_cuddle_minute_check.hour

    # We define our own custom time checks here

    def cuddle_minute_check():
        #weather_change()
        #random_music_change()

        return

    def cuddle_quarter_hour_check():
        pass

    def cuddle_half_hour_check():
        pass

    def cuddle_hour_check():
        pass

    # Extras option registration
    jn_plugins.registerExtrasOption(
        option_name="Cuddle",
        visible_if="store.Natsuki.isLove(higher=True)",
        jump_label="zom_cuddle_start"
    )

#####################################
#                                   #
# Image Defenitions                 #
#                                   #
#####################################

#######################
# Default Expressions #
#######################

# Eyes open, mouth closed
image zom_cuddle open closed = "mod_assets/natsuki/cuddle/eyes_open_mouth_closed.png"

# Eyes open, mouth open
image zom_cuddle open open = "mod_assets/natsuki/cuddle/eyes_open_mouth_open.png"

# Eyes closed, mouth closed
image zom_cuddle closed closed = "mod_assets/natsuki/cuddle/eyes_closed_mouth_closed.png"

# Eyes closed, mouth open
image zom_cuddle closed open = "mod_assets/natsuki/cuddle/eyes_closed_mouth_open.png"

#######################
# Pooled Tears        #
#######################

# Eyes open w/ tears, mouth closed
image zom_cuddle open closed tears = "mod_assets/natsuki/cuddle/eyes_open_mouth_closed_tears.png"

# Eyes open w/ tears, mouth open
image zom_cuddle open open tears = "mod_assets/natsuki/cuddle/eyes_open_mouth_open_tears.png"

# Eyes closed w/ tears, mouth closed
image zom_cuddle closed closed tears = "mod_assets/natsuki/cuddle/eyes_closed_mouth_closed_tears.png"

# Eyes closed w/ tears, mouth open
image zom_cuddle closed open tears = "mod_assets/natsuki/cuddle/eyes_closed_mouth_open_tears.png"

#######################
# Cat Smug            #
#######################

# Eyes open, mouth smug
image zom_cuddle open cat = "mod_assets/natsuki/cuddle/eyes_open_mouth_cat.png"

# Eyes closed, mouth smug
image zom_cuddle closed cat = "mod_assets/natsuki/cuddle/eyes_closed_mouth_cat.png"

#######################
# Pursed              #
#######################

# Eyes open, mouth pursed
image zom_cuddle open pursed = "mod_assets/natsuki/cuddle/eyes_open_mouth_pursed.png"

# Eyes closed, mouth pursed
image zom_cuddle closed pursed = "mod_assets/natsuki/cuddle/eyes_closed_mouth_pursed.png"

##################
# Idle Blocks    #
##################

image zom_cuddle idle default:
    block:
        # Blinking Suki
        choice:
            "zom_cuddle open closed"
            pause 5
            "zom_cuddle closed closed"
            pause 0.1
            "zom_cuddle open closed"
            pause 6
            "zom_cuddle closed closed"
            pause 0.1
            "zom_cuddle open closed"
            pause 5
            "zom_cuddle closed closed"
            pause 0.1

        # Blinking, but MORE
        choice:
            "zom_cuddle open closed"
            pause 6
            "zom_cuddle closed closed"
            pause 0.1
            "zom_cuddle open closed"
            pause 3
            "zom_cuddle open open"
            pause 5
            "zom_cuddle closed open"
            pause 0.1
            "zom_cuddle open open"
            pause 6
            "zom_cuddle open closed"
            pause 3
            "zom_cuddle closed closed"
            pause 0.1

        # Closed eyes
        choice:
            "zom_cuddle closed closed"
            pause 7
            "zom_cuddle closed open"
            pause 6
            "zom_cuddle closed closed"
            pause 7
            "zom_cuddle closed open"
            pause 7
            "zom_cuddle closed closed"
            pause 6

        # Smug Suki :3
        choice:
            "zom_cuddle open cat"
            pause 6
            "zom_cuddle closed cat"
            pause 0.1
            "zom_cuddle open cat"
            pause 7
            "zom_cuddle closed cat"
            pause 0.1

        repeat

image zom_cuddle idle wait:
    block:
        choice:
            "zom_cuddle open closed"
            pause 5
            "zom_cuddle closed closed"
            pause 0.1
            "zom_cuddle open closed"
            pause 6
            "zom_cuddle closed closed"
            pause 0.1
            "zom_cuddle open closed"
            pause 5
            "zom_cuddle closed closed"
            pause 0.1
        choice:
            "zom_cuddle open closed"
            pause 6
            "zom_cuddle closed closed"
            pause 0.1
            "zom_cuddle open closed"
            pause 4
            "zom_cuddle closed closed"
            pause 0.1
            "zom_cuddle open closed"
            pause 6
            "zom_cuddle closed closed"
            pause 0.1
        repeat

image zom_cuddle tearing up:
    block:
        "zom_cuddle open closed"
        pause 5
        "zom_cuddle closed closed"
        pause 0.1
        "zom_cuddle open closed"
        pause 6
        "zom_cuddle closed closed"
        pause 3
        "zom_cuddle open closed"
        pause 3
        "zom_cuddle closed closed"
        pause 6
        "zom_cuddle open closed tears"
        pause 2
        "zom_cuddle closed closed tears"
        pause 0.1
        "zom_cuddle open closed tears"
        pause 1
        "zom_cuddle closed closed tears"
        pause 0.1
        "zom_cuddle open closed tears"


#####################################
#                                   #
# Labels                            #
#                                   #
#####################################

label zom_cuddle_start:
    $ player_initial = jn_utils.getPlayerInitial()
    $ zom_cuddle_time = persistent._zom_cuddle_suki.get("minutes_cuddled")
    $ zom_has_cuddled = persistent._zom_cuddle_suki.get("natsuki_has_cuddled")

    $ chosen_tease = jn_utils.getRandomTease()

    $ zom_cuddle.SUKI.save_outfit()

    # Beware, these if statements could be classified as a war crime
    # (This is only temporary please dont kill me :D)
    if (
        ((zom_has_cuddled and zom_cuddle_time >=60)
        and not (zom_cuddle.DEBUG_MODE and not zom_cuddle.DEBUG_HAS_CUDDLED and zom_cuddle.DEBUG_MINUTES_CUDDLED < 60))
        or (zom_cuddle.DEBUG_MODE and zom_cuddle.DEBUG_HAS_CUDDLED and zom_cuddle.DEBUG_MINUTES_CUDDLED >= 60)
    ):
        n 4kwmbgl "I was wondering when you were gonna ask."
        n 5kwmssl "You sure {i}love{/i} cuddling with me,{w=0.67}{nw}"
        extend 5klldvl " don't you,{w=0.4} [chosen_tease]?"
        n 2kwmbgl "Just let me get changed first,{w=0.5}{nw}"
        extend 2uwlcsl " 'kay?"

    elif (
        (zom_has_cuddled
        and not (zom_cuddle.DEBUG_MODE and not zom_cuddle.DEBUG_HAS_CUDDLED))
        or (zom_cuddle.DEBUG_MODE and zom_cuddle.DEBUG_HAS_CUDDLED)
    ):
        n 1kslsmf "..."
        n 1knmssf "A-{w=0.2}alright."
        n 5ktrdvf "If you really want to...{w=0.75}{nw}"
        extend 1kwmssf " I guess that's fine."
        n 2kllsmf "Just...{w=1}{nw}"
        extend 1kwmcsf " I'm gonna get changed first..."

    else:
        n 1uskemlesh "W-{w=0.2}what!?{w=0.75}{nw}"
        extend 1cnmemfsbl " [player_initial]-{w=0.2}[player],{w=0.2} y-{w=0.2}you want to..."
        n 2fcsunfsbl "..."
        n 2ccsunfsbl "..."
        n 2fcsupfsbl "Ugh...{w=0.3}{nw}"
        extend 2cdremf " f{w=0.2}-fine!"
        n 5cwmemf "Only because it is you,{w=0.2} okay?"
        n 4cdlnvl "I-{w=0.2}I'm just gonna put on something more comfortable first-!"

    show black zorder JN_BLACK_ZORDER with Dissolve(0.5)

    $ jnPause(0.5)
    play audio chair_out

    $ jnPause(2.5)
    play audio drawer

    $ jnPause(2.5)
    play audio clothing_ruffle

    $ jnPause(1)
    n "N-{w=0.2}no peeking!{w=0.75} Hmp..."

    $ jnPause(1)
    $ zom_cuddle.SUKI.wear_cuddle_outfit()

    play audio chair_in
    $ jnPause(1.5)

    show natsuki 5kwmnvl
    hide black with Dissolve(0.5)

    if (
        (zom_has_cuddled
        and not (zom_cuddle.DEBUG_MODE and not zom_cuddle.DEBUG_HAS_CUDDLED))
        or (zom_cuddle.DEBUG_MODE and zom_cuddle.DEBUG_HAS_CUDDLED)
    ):
        n 4klrdvf "..."
        n 5kwmssf "Well...?{w=0.5}{nw}"
        extend 4kwmcsf " What are you waiting for?"

    else:
        n 4kllnvf "..."
        n 4kwmflf "Are we...{w=0.75}{nw}"
        extend 4kdwnvf " really doing this?"
        n 4ksrsmf "I-{w=0.2}I mean..."
        n 2ksqssf "It was about time you asked."
        n 4kllpof "Just...{w=0.75}{nw}"
        extend 4fwmssf " get over here already,{w=0.5}{nw}"
        extend 5kwmnvf " d-{w=0.2}dummy."

    show black zorder JN_BLACK_ZORDER with Dissolve(1)
    show zom_cuddle closed closed zorder zom_cuddle.CUDDLE_ZORDER

    $ jnPause(1)
    play audio chair_out

    $ jnPause(2.5)

    hide black with Dissolve(1)

    # This starts the cuddle session so we can track and record how long it took
    $ zom_cuddle.SUKI.session_start()

    if not zom_has_cuddled or (zom_cuddle.DEBUG_MODE and not zom_cuddle.DEBUG_HAS_CUDDLED):
        $ chosen_endearment = jn_utils.getRandomEndearment()

        show zom_cuddle tearing up
        $ jnPause(27)

        show zom_cuddle open open tears
        n "S-{w=0.2}sorry..."

        show zom_cuddle closed open tears
        n "I don't know why i'm getting so worked up."

        show zom_cuddle open closed tears
        n "..."

        show zom_cuddle open open tears
        n "[player]."

        show zom_cuddle closed open tears
        n "I love you.{w=0.75}{nw}"

        show zom_cuddle open open tears
        extend " So much."

        show zom_cuddle open closed tears
        menu:
            "I love you too, [n_name].":
                show zom_cuddle open open tears

        show zom_cuddle open open tears
        n "T-{w=0.2}thanks, [chosen_endearment]..."

        show zom_cuddle closed open tears
        n "It...{w=0.5} means a lot to me."

        show zom_cuddle closed closed tears
        $ jnPause(5)

        show zom_cuddle open closed tears
        $ jnPause(6)

        show zom_cuddle closed closed tears
        $ jnPause(0.1)

        show zom_cuddle open closed tears
        $ jnPause(3)

        show zom_cuddle closed closed tears
        $ jnPause(0.1)

        show zom_cuddle open closed
        $ jnPause(6)

        show zom_cuddle open open
        n "[player]?"

        show zom_cuddle open cat
        n "We should...{w=0.75}{nw}"

        show zom_cuddle closed cat
        extend " do this more often..."

        show zom_cuddle open closed
        $ jnPause(6)

        show zom_cuddle open pursed
        n "Y-{w=0.34}you can let me know when you wanna stop..."

        show zom_cuddle open open
        n "I might choose to keep you in my arms though,{w=0.99} ehehe!"

    show zom_cuddle idle default zorder zom_cuddle.CUDDLE_ZORDER
    $ zom_cuddle.UI_MANAGER.show_ui()
    $ zom_cuddle.UI_MANAGER.set_buttons_enabled(True)
    # FALL THROUGH

label zom_cuddle_loop:
    # Run our time checks! This way the weather and music can change
    # Yeah, I practically copied this from ch30, what about it? :3c
    python:
        _cuddle_now = datetime.datetime.now()

        if zom_cuddle.last_cuddle_minute_check is not _cuddle_now.minute:
            zom_cuddle.cuddle_minute_check()
            zom_cuddle.last_cuddle_minute_check = _cuddle_now

            if zom_cuddle.last_cuddle_minute_check.minute in (0, 15, 30, 45):
                zom_cuddle.cuddle_quarter_hour_check()

                if zom_cuddle.last_cuddle_minute_check.minute in (0, 30):
                    zom_cuddle.cuddle_half_hour_check()

        if zom_cuddle.last_cuddle_hour_check is not _cuddle_now.hour:
            zom_cuddle.cuddle_hour_check()
            zom_cuddle.last_cuddle_hour_check = _now.hour


    $ jnPause(1)
    jump zom_cuddle_loop

label zom_cuddle_menu:
    $ zom_cuddle.UI_MANAGER.hide_ui()
    $ zom_cuddle.UI_MANAGER.set_buttons_enabled(False)

    show zom_cuddle open closed
    menu:
        n "What's up?"

        "Let's stop now.":
            # Random 1 in 4 chance for her to ask the player to stay, as long as she hasn't already asked
            if (random.randint(0, 3) == 0) and not (zom_cuddle.SUKI.player_already_stayed):
                show zom_cuddle open pursed
                n "Do we have to?"

                show zom_cuddle closed pursed
                n "Could you...{w=0.75}{nw}"

                show zom_cuddle open pursed
                extend " keep holding me like this?"

                menu:
                    n "For just a little longer..."

                    "Okay.":
                        $ zom_cuddle.SUKI.player_already_stayed = True

                        show zom_cuddle open open
                        n "T-{w=0.2}thanks..."

                        show zom_cuddle open closed tears
                        n "It...{w=0.75}{nw}"

                        show zom_cuddle closed closed tears
                        extend " means a lot to me."

                        show zom_cuddle open cat
                        n "Now hold me tighter already,{w=0.2} {chosen_tease}."

                    "Sorry, I can't right now.":
                        show zom_cuddle open closed
                        n "F-{w=0.2}fine."

                        show zom_cuddle open cat
                        n "But you're holding me for twice as long next time to make up for it."

                        jump zom_cuddle_end

            else:
                show zom_cuddle open open
                n "Awee-{w=0.2} fine."
                show zom_cuddle open pursed
                n "I'll miss your warmth..."
                jump zom_cuddle_end

        "Nothing.":
            pass

    show zom_cuddle idle default

    $ zom_cuddle.UI_MANAGER.show_ui()
    $ zom_cuddle.UI_MANAGER.set_buttons_enabled(True)

    return

label zom_cuddle_kiss:
    # Disable the buttons so they cant be clicked mid-dialogue
    $ zom_cuddle.UI_MANAGER.set_buttons_enabled(False)

    # We increment the kiss count here early, since this label is left early
    # if we jump to zom_cuddle_consecutive_kiss
    $ zom_cuddle.SUKI.kiss()

    $ player_initial = jn_utils.getPlayerInitial()
    $ random_response_index = random.randint(0, 2)

    show zom_cuddle open pursed

    if random_response_index == 0:
        n "[player_initial]-{w=0.2}[player]...?"

    elif random_response_index == 1:
        n "...?"

    else:
        n "[player]..."

    show zom_cuddle closed pursed
    $ jnPause(1)

    show black zorder JN_BLACK_ZORDER with Dissolve(1)
    $ jnPause(1)

    play audio kiss
    $ jnPause(0.25)

    # At this point the player can kiss Suki again, where we jump to the consecutive kiss label
    $ zom_cuddle.UI_MANAGER.set_consecutive_kiss(True)
    $ zom_cuddle.UI_MANAGER.set_kiss_enabled(True)

    # Wait 2 seconds so the button can be pressed
    $ jnPause(2)

    # Kiss button was not pressed, so we disable the buttons for dialogue,
    # Then return to the main loop
    $ zom_cuddle.UI_MANAGER.set_kiss_enabled(False)
    $ zom_cuddle.UI_MANAGER.set_consecutive_kiss(False)

    $ zom_cuddle.SUKI.end_kiss_run()

    hide black with Dissolve(1)
    $ jnPause(1)

    $ random_response_index = random.randint(0, 3)

    show zom_cuddle open pursed
    n "..."

    if random_response_index == 0:
        show zom_cuddle open cat
        n "Jeez...{w=1}{nw}"

        show zom_cuddle closed cat
        extend " You really are such a tease sometimes."

    elif random_response_index == 1:
        show zom_cuddle open closed tears
        n "T-{w=0.2}thanks,{w=0.5}{nw}"

        show zom_cuddle closed closed tears
        extend " I really needed that..."

    elif random_response_index == 2:
        show zom_cuddle open open
        n "I love you,{w=0.2} [player]."

        show zom_cuddle open closed
        n "And,{w=0.5}{nw}"

        show zom_cuddle closed closed
        extend " you should do that more often."

    else:
        show zom_cuddle open open
        n "You know what?"

        show zom_cuddle closed pursed
        $ jnPause(1)

        show black zorder JN_BLACK_ZORDER with Dissolve(1)
        $ jnPause(1)

        play audio kiss
        $ jnPause(1)

        hide black with Dissolve(1.25)
        $ jnPause(1)

        show zom_cuddle open closed
        n "There."

        show zom_cuddle closed cat
        n "Now we're even."

    show zom_cuddle idle default

    # Re-enable the buttons before we return to the main loop
    $ zom_cuddle.UI_MANAGER.set_buttons_enabled(True)
    return

label zom_cuddle_consecutive_kiss:
    $ zom_cuddle.UI_MANAGER.set_kiss_enabled(False)
    $ zom_cuddle.SUKI.kiss()

    $ player_initial = jn_utils.getPlayerInitial()
    $ random_first_response_chance = random.randint(0, 5)

    if random_first_response_chance == 0:
        n "[player_initial]-{w=0.2}[player]...!"

    elif random_first_response_chance == 1:
        n "...!"

    $ jnPause(0.5)
    $ random_kiss_sound = random.randint(0, 2)

    # Chance for different kiss sounds with slightly higher or lower pitch so the sound
    # isn't repetative
    if random_kiss_sound == 0:
        play audio "mod_assets/sfx/zom_cuddle/kiss_high.ogg"

    elif random_kiss_sound == 1:
        play audio "mod_assets/sfx/zom_cuddle/kiss_low.ogg"

    else:
        play audio kiss

    # Here we re-enable the kiss button to be clicked again if she has been kissed 5 or less times
    # in this consecitive kiss run
    $ jnPause(0.2)
    if zom_cuddle.SUKI.consecutive_kisses_this_run <= 6:
        $ zom_cuddle.UI_MANAGER.set_kiss_enabled(True)

    # After two seconds have passed without the button being pressed,
    # we disable the button and finish the label
    $ jnPause(2)

    $ zom_cuddle.UI_MANAGER.set_kiss_enabled(False)

    # 1/4 chance for Natsuki to kiss the player an extra time
    $ kiss_chance = random.randint(0, 3)
    if kiss_chance == 0:
        jump zom_cuddle_consecutive_kiss

    hide black with Dissolve(1)
    $ jnPause(1)

    show zom_cuddle open pursed

    $ random_response_index = random.randint(0, 2)

    if zom_cuddle.SUKI.consecutive_kisses_this_run >= 6:
        n "[player_initial]-{w=0.2}[player]..."

        show zom_cuddle closed pursed
        n "Sorry,{w=1}{nw}"

        show zom_cuddle open pursed
        extend " I don't think my heart could take any more."

    elif (random.choice([True, False])):
        n "[player]!{w=1}{nw}"

        show zom_cuddle closed pursed
        extend " Jeez,{w=1}{nw}"

        show zom_cuddle open pursed
        extend " I need to breathe, you know."

    else:
        n "[player_initial]-{w=0.2}[player]...!"

        show zom_cuddle closed cat
        n "Jeez,{w=1}{nw}"

        show zom_cuddle open cat
        extend " someone's flirty today."

        show zom_cuddle open pursed
        n "D-{w=0.2}don't get me wrong!{w=0.75}{nw}"

        show zom_cuddle closed pursed
        extend " It's not like...{w=1}{nw}"

        show zom_cuddle open pursed
        extend " I {i}don't{/i} like it..."

    show zom_cuddle open open
    n "But...{w=0.5} you must really love me,{w=0.5}{nw}"

    show zom_cuddle open cat
    extend " kissing me over and over like that..."

    $ zom_cuddle.SUKI.end_kiss_run()

    $ zom_cuddle.UI_MANAGER.set_consecutive_kiss(False)
    $ zom_cuddle.UI_MANAGER.set_buttons_enabled(True)

    # We need to jump here since this label is reached via a jump, nothing to return to
    show zom_cuddle idle default
    jump zom_cuddle_loop

label zom_cuddle_end:
    $ zom_cuddle.UI_MANAGER.set_buttons_enabled(False)
    $ zom_cuddle.UI_MANAGER.hide_ui()

    show black zorder JN_BLACK_ZORDER with Dissolve(1)
    hide zom_cuddle

    # This ends the cuddle session and updates our persistent variables
    $ zom_cuddle.SUKI.session_end()

    $ jnPause(1)

    n "Let me get back into my other clothes then..."

    $ jnPause(2.5)
    play audio clothing_ruffle

    # Restore previous outfit
    $ zom_cuddle.SUKI.restore_outfit()

    $ jnPause(2.5)
    play audio drawer

    $ jnPause(2.5)
    play audio chair_in

    $ jnPause(2.5)
    hide black with Dissolve(1)

    jump ch30_loop

#####################################
#                                   #
# UI                                #
#                                   #
#####################################

screen zom_cuddle_ui():
    zorder zom_cuddle._UI_ZORDER

    # Options
    style_prefix "hkb"
    vbox:
        xpos 1000
        ypos 300

        textbutton _("Hey {0}...".format(n_name)):
            style "hkbd_option"
            action [
                Function(renpy.call, "zom_cuddle_menu"),
                SensitiveIf(zom_cuddle.UI_MANAGER.get_talk_enabled())
            ]

        if (
            persistent._zom_cuddle_suki.get("minutes_cuddled") >= 60
            or zom_cuddle.DEBUG_MODE
            and zom_cuddle.DEBUG_MINUTES_CUDDLED >=60
        ):
            if zom_cuddle.UI_MANAGER.get_consecutive_kiss():
                textbutton _("Kiss"):
                    style "hkbd_option"
                    action [
                        Function(renpy.jump, "zom_cuddle_consecutive_kiss"),
                        SensitiveIf(zom_cuddle.UI_MANAGER.get_kiss_enabled())
                    ]

            else:
                textbutton _("Kiss"):
                    style "hkbd_option"
                    action [
                        Function(renpy.call, "zom_cuddle_kiss"),
                        SensitiveIf(zom_cuddle.UI_MANAGER.get_kiss_enabled())
                    ]
