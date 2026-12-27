# Our persistent dictionary for this submod
default persistent._zom_cuddle_suki = {
    "minutes_cuddled": 0.0,
    "kiss_count": 0,
    "first_cuddle": None,
    "sessions": 0,
    "avg_session_length": 0.0,
    "seen_kiss_unlock": False
}

init 100 python in zom_cuddle:

    import store
    import time
    import copy
    import datetime
    import random

    from store import persistent
    from store import jn_utils
    from store import jn_plugins
    from store import jn_outfits
    from store import jn_atmosphere
    from store import jn_random_music
    from store import jn_custom_music
    from store import config

    _CONFIG_VER = "1.0.02"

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

    # If persistent variables will be logged after each cuddle session
    DEBUG_LOGGING = False

    #######################

    # Zorder Variables
    CUDDLE_ZORDER = 7

    HEADPAT_ZORDER = 8

    _UI_ZORDER = 9


    ###################################################
    #                                                 #
    # CUDDLE MANAGEMENT CLASS                         #
    #                                                 #
    # Pretty much all of our functions and            #
    # variables related to cuddle sessions            #
    #                                                 #
    ###################################################

    class cuddle_manager:
        """
        Management class for cuddle variables
        """
        def __init__(self):
            self.natsuki_has_cuddled = False
            self.last_outfit = None
            self.cuddle_start_time = None
            self.player_already_stayed = False
            self.headpats_active = False
            self.kisses_unlocked = False

            self.kisses_this_session = 0
            self.consecutive_kisses_this_run = 0

            # natsuki_has_cuddled conditional
            if persistent._zom_cuddle_suki.get("sessions") >= 1:
                self.natsuki_has_cuddled = True

            # kisses_unlocked conditional
            if persistent._zom_cuddle_suki.get("seen_kiss_unlock"):
                self.kisses_unlocked = True

        ###########################
        # SESSION CONTROLLERS     #
        ###########################

        def session_start(self):
            """
            Starts the cuddle session by setting key variables
            """
            self.cuddle_start_time = time.time()
            self.kisses_this_session = 0
            self.consecutive_kisses_this_run = 0

            # If we don't have a first cuddle time, set it to right now
            if persistent._zom_cuddle_suki.get("first_cuddle") is None:
                persistent._zom_cuddle_suki["first_cuddle"] = datetime.datetime.now()

            # Increment our session counter
            persistent._zom_cuddle_suki["sessions"] += 1

            if not self.natsuki_has_cuddled:
                self.natsuki_has_cuddled = True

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

            # Calculate our avg session length
            if persistent._zom_cuddle_suki.get("avg_session_length") is not None:
                minutes_cuddled = persistent._zom_cuddle_suki.get("minutes_cuddled")
                sessions = persistent._zom_cuddle_suki.get("sessions")

                avg_session_length = round((minutes_cuddled / sessions), 2)

                persistent._zom_cuddle_suki["avg_session_length"] = avg_session_length

            #############
            # Debug Log #
            #############

            minutes_cuddled = persistent._zom_cuddle_suki.get("minutes_cuddled")
            kiss_count = persistent._zom_cuddle_suki.get("kiss_count")
            first_cuddle = (persistent._zom_cuddle_suki.get("first_cuddle")).isoformat()
            sessions = persistent._zom_cuddle_suki.get("sessions")
            avg_session_length = persistent._zom_cuddle_suki.get("avg_session_length")
            kisses_unlocked = SUKI.kisses_unlocked

            if DEBUG_LOGGING:
                jn_utils.log(
                    "Total Cuddled: {0}, Kiss Count: {1}, First Cuddle: {2}, Sessions: {3}, Avg Session: {4}, Kiss Unlocked: {5}".format(minutes_cuddled, kiss_count, first_cuddle, sessions, avg_session_length, kisses_unlocked)
                )

        ###########################
        # OUTFIT CONTROLLERS      #
        ###########################

        def save_outfit(self):
            """
            Saves Natsuki's outfit so it can be restored after the cuddle session
            """
            self.last_outfit = copy.copy(jn_outfits.getOutfit(store.Natsuki.getOutfitName()))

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

        ###########################
        # KISS CONTROLLERS        #
        ###########################

        def kiss(self):
            """
            Updates persistent and local class variables for kissing Suki
            """

            persistent._zom_cuddle_suki["kiss_count"] += 1
            self.kisses_this_session += 1
            self.consecutive_kisses_this_run += 1

        def end_kiss_run(self):
            """
            Resets the consecutive kiss counter
            """
            self.consecutive_kisses_this_run = 0

        def set_kiss_unlocked(self):
            """
            Unlocks the kiss feature
            """
            persistent._zom_cuddle_suki["seen_kiss_unlock"] = True
            self.kisses_unlocked = True

        ###########################
        # HEADPAT CONTROLLERS     #
        ###########################

        def set_active_headpats(self, active):
            self.headpats_active = active

            if not self.headpats_active:
                config.mouse = None 

    SUKI = cuddle_manager()

    ###################################################
    #                                                 #
    # UI MANAGEMENT CLASS                             #
    #                                                 #
    # Functions and variables related                 #
    # to managing the UI                              #
    #                                                 #
    ###################################################

    class cuddle_ui_manager:
        """
        Management class for handling the cuddle ui
        """
        def __init__(self):
            self.talk_enabled = False
            self.music_enabled = False
            self.kiss_enabled = False
            self.consecutive_kiss = False

        def set_buttons_enabled(self, state):
            """
            Sets the enabled state of both buttons
            """
            self.talk_enabled = state
            self.music_enabled = state
            self.kiss_enabled = state

        def set_talk_enabled(self, state):
            """
            Sets the enabled state of the talk button
            """
            self.talk_enabled = state

        def set_music_enabled(self, state):
            """
            Sets the enabled state of the music button
            """
            self.music_enabled = state

        def set_kiss_enabled(self, state):
            """
            Sets the enabled state of the kiss button
            """
            self.kiss_enabled = state

        def set_consecutive_kiss(self, state):
            """
            Sets if consecutive kiss is enabled, overwrites regular kiss button, but needs
            kiss_enabled to be true for the button to be clicked
            """
            self.consecutive_kiss = state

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

    UI_MANAGER = cuddle_ui_manager()

    ###################################################
    #                                                 #
    # TIME CHECK CLASS & FUNCTIONS                    #
    #                                                 #
    ###################################################

    class time_check():
        """
        Time check management class
        """

        def __init__(self):
            self.time_check_calls = []

        def register_time_check_action(self, callback=None, priority=100):
            """
            Registers a callback to this time check object

            IN:

                callback - function: The function to run on this time check

                priority - int: Sort order; lower int runs first
            """
            if callback is None:
                return

            if not callable(callback):
                return

            if callback in self.time_check_calls:
                return

            self.time_check_calls.append((callback, priority))
            self.time_check_calls.sort(key=lambda action: action[1])

        def _run_funcs(self):
            """
            Runs all callbacks registered to this time check object
            """
            if not self.time_check_calls:
                return

            for callback, priority in self.time_check_calls:
                callback()

    MINUTE_CHECK = time_check()
    QUARTER_HOUR_CHECK = time_check()
    HALF_HOUR_CHECK = time_check()
    HOUR_CHECK = time_check()

    def clean_weather_change():
        """
        Cleaned up version of vanilla weather change, random quips and desktop notifications are removed
        """
        store.main_background.checkRedraw()
        jn_atmosphere.updateSky()

        return

    QUARTER_HOUR_CHECK.register_time_check_action(
        clean_weather_change
    )

    def clean_random_music_change():
        """
        Cleaned up version of vanilla random music change, with quips and other fluff removed.
        """

        # You do not want to know how long it took me to figure this out
        playlist_module = getattr(store, "jn_music_playlists", None)
        if playlist_module is not None and getattr(playlist_module, "active", False):
            return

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

    QUARTER_HOUR_CHECK.register_time_check_action(
        clean_random_music_change
    )

    def check_unlocks():
        if not SUKI.kisses_unlocked:
            this_session = (time.time() - SUKI.cuddle_start_time)
            total_cuddle_time = persistent._zom_cuddle_suki.get("minutes_cuddled") + this_session

            sessions = persistent._zom_cuddle_suki.get("sessions")

            if (
                sessions >= 3 and total_cuddle_time >= 45.0
                or total_cuddle_time >= 60.0
            ):
                renpy.call("zom_cuddle_kiss_unlock")

    MINUTE_CHECK.register_time_check_action(
        check_unlocks
    )

    # Time check vars
    last_cuddle_minute_check = datetime.datetime.now()
    last_cuddle_hour_check = last_cuddle_minute_check.hour

    # Extras option registration
    jn_plugins.registerExtrasOption(
        option_name="Cuddle",
        visible_if="store.Natsuki.isLove(higher=True)",
        jump_label="zom_cuddle_start"
    )

    ###################################################
    #                                                 #
    # HEADPAT FUNCTIONS                               #
    #                                                 #
    # Functions are essentially identical to the      #
    # ones in script-headpats.rpy                     #
    # this way we can avoid modifying vanilla         #
    # vars since we don't have to                     #
    #                                                 #
    ###################################################

    _last_mouse_position = None
    _cursor_in_active_area = False
    _no_headpats_count = 0

    def _get_mouse_position_changed():
        """
        Returns whether the current mouse position has changed compared to the last mouse position given as stored under _last_mouse_position.
        """
        if _last_mouse_position is None or _last_mouse_position != renpy.get_mouse_pos():
            return True

        return False

    def _set_cursor_in_active_area(is_active):
        """
        Sets whether the cursor is in the active pat area for Natsuki.__capped_aff_dates.
        Needed as SetVariable on hovered/unhovered doesn't function properly on mousearea elements; thanks Ren'Py.

        IN:
            - is_active - bool state to set
        """
        global _cursor_in_active_area
        _cursor_in_active_area = is_active

#####################################
#                                   #
# Image Definitions                 #
#                                   #
#####################################

#######################
# Default Expressions #
#######################

# Eyes open, mouth closed
image zom_cuddle open closed = "mod_assets/natsuki/zom_cuddle/eyes_open_mouth_closed.png"

# Eyes open, mouth open
image zom_cuddle open open = "mod_assets/natsuki/zom_cuddle/eyes_open_mouth_open.png"

# Eyes closed, mouth closed
image zom_cuddle closed closed = "mod_assets/natsuki/zom_cuddle/eyes_closed_mouth_closed.png"

# Eyes closed, mouth open
image zom_cuddle closed open = "mod_assets/natsuki/zom_cuddle/eyes_closed_mouth_open.png"

#######################
# Pooled Tears        #
#######################

# Eyes open w/ tears, mouth closed
image zom_cuddle open closed tears = "mod_assets/natsuki/zom_cuddle/eyes_open_mouth_closed_tears.png"

# Eyes open w/ tears, mouth open
image zom_cuddle open open tears = "mod_assets/natsuki/zom_cuddle/eyes_open_mouth_open_tears.png"

# Eyes closed w/ tears, mouth closed
image zom_cuddle closed closed tears = "mod_assets/natsuki/zom_cuddle/eyes_closed_mouth_closed_tears.png"

# Eyes closed w/ tears, mouth open
image zom_cuddle closed open tears = "mod_assets/natsuki/zom_cuddle/eyes_closed_mouth_open_tears.png"

#######################
# Cat Smug            #
#######################

# Eyes open, mouth smug
image zom_cuddle open cat = "mod_assets/natsuki/zom_cuddle/eyes_open_mouth_cat.png"

# Eyes closed, mouth smug
image zom_cuddle closed cat = "mod_assets/natsuki/zom_cuddle/eyes_closed_mouth_cat.png"

#######################
# Pursed              #
#######################

# Eyes open, mouth pursed
image zom_cuddle open pursed = "mod_assets/natsuki/zom_cuddle/eyes_open_mouth_pursed.png"

# Eyes closed, mouth pursed
image zom_cuddle closed pursed = "mod_assets/natsuki/zom_cuddle/eyes_closed_mouth_pursed.png"

#######################
# Headpats Popup      #
#######################

# Transform so the headpat effect shows up at the right ypos
transform zom_cuddle_yoffset:
    ypos -100

# Similar to headpats_effect_popup with 
image zom_cuddle_headpats_popup:
    block:
        choice:
            "mod_assets/extra/headpats/headpat_poof_a.png"
            xpos 200
            ease 0.33 alpha 1.0 yoffset -30
        choice:
            "mod_assets/extra/headpats/headpat_poof_b.png"
            xpos -200
            ease 0.33 alpha 1.0 yoffset -30
        choice:
            "mod_assets/extra/headpats/headpat_poof_c.png"
            xpos -200
            ease 0.33 alpha 1.0 yoffset -30
        choice:
            "mod_assets/extra/headpats/headpat_poof_d.png"
            xpos -200
            ease 0.33 alpha 1.0 yoffset -30
        choice:
            "mod_assets/extra/headpats/headpat_poof_e.png"
            xpos 200
            ease 0.33 alpha 1.0 yoffset -30

    snap_popup_fadeout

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

image zom_cuddle headpats active:
    block:
        choice:
            "zom_cuddle closed pursed"
        
        choice:
            "zom_cuddle closed cat"

        choice:
            "zom_cuddle closed cat"

        choice:
            "zom_cuddle closed closed"

image zom_cuddle headpats inactive:
    block:
        "zom_cuddle open pursed"
        pause 2.7
        "zom_cuddle closed pursed"
        pause 0.1
        "zom_cuddle open pursed"
        pause 3
        "zom_cuddle closed pursed"
        pause 0.1

        repeat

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
                SensitiveIf(zom_cuddle.UI_MANAGER.talk_enabled)
            ]

        # I'm not smart enough to get this to work with music playlists D:
        # Safely checks if the music playlists submod is installed and active
        # If it is not, we show the music button
        if "jn_music_playlists" in globals():
            if not jn_music_playlists.active:
                textbutton _("Music"):
                    style "hkbd_option"
                    action [
                        Function(renpy.call, "zom_cuddle_music_menu"),
                        SensitiveIf(zom_cuddle.UI_MANAGER.music_enabled)
                    ]

        else:
            textbutton _("Music"):
                style "hkbd_option"
                action [
                    Function(renpy.call, "zom_cuddle_music_menu"),
                    SensitiveIf(zom_cuddle.UI_MANAGER.music_enabled)
                ]

        if (
            zom_cuddle.SUKI.kisses_unlocked
        ):
            if zom_cuddle.UI_MANAGER.consecutive_kiss:
                textbutton _("Kiss"):
                    style "hkbd_option"
                    action [
                        Function(renpy.jump, "zom_cuddle_consecutive_kiss"),
                        SensitiveIf(zom_cuddle.UI_MANAGER.kiss_enabled)
                    ]

            else:
                textbutton _("Kiss"):
                    style "hkbd_option"
                    action [
                        Function(renpy.call, "zom_cuddle_kiss"),
                        SensitiveIf(zom_cuddle.UI_MANAGER.kiss_enabled)
                    ]

screen zom_cuddle_headpats():
    zorder zom_cuddle.CUDDLE_ZORDER

    mousearea:
        area (306, 0, 565, 200)
        hovered Function(zom_cuddle._set_cursor_in_active_area, True)
        unhovered Function(zom_cuddle._set_cursor_in_active_area, False)
        focus_mask None

#####################################
#                                   #
# Labels                            #
#                                   #
#####################################

label zom_cuddle_start:
    $ player_initial = jn_utils.getPlayerInitial()
    $ zom_cuddle_time = persistent._zom_cuddle_suki.get("minutes_cuddled")

    $ chosen_tease = jn_utils.getRandomTease()

    $ zom_cuddle.SUKI.save_outfit()

    if zom_cuddle.SUKI.natsuki_has_cuddled and zom_cuddle_time >= 60.0:
        n 4kwmbgl "I was wondering when you were gonna ask."
        n 5kwmssl "You sure {i}love{/i} cuddling with me,{w=0.67}{nw}"
        extend 5klldvl " don't you?"
        n 2kwmbgl "Just let me get changed first,{w=0.5}{nw}"
        extend 2uwlcsl " 'kay?"

    elif zom_cuddle.SUKI.natsuki_has_cuddled:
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
        n 5cwmemf "Only because it's you,{w=0.2} okay?"
        n 4cdlnvl "I-{w=0.2}I'm just gonna put on something more comfortable first-!"

    show black zorder JN_BLACK_ZORDER with Dissolve(0.5)

    $ jnPause(0.5)
    play audio chair_out

    $ jnPause(2.5)
    play audio drawer

    $ jnPause(2.5)
    play audio clothing_ruffle

    $ jnPause(1)

    $ cuddle_descriptor = "Ehehe" if zom_cuddle.SUKI.natsuki_has_cuddled else "Hmph"
    n "N-{w=0.2}no peeking!{w=0.75} [cuddle_descriptor]..."

    $ jnPause(1)
    $ zom_cuddle.SUKI.wear_cuddle_outfit()

    play audio chair_in
    $ jnPause(1.5)

    show natsuki 5kwmnvl
    hide black with Dissolve(0.5)

    if zom_cuddle.SUKI.natsuki_has_cuddled:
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

    # PGC uses a different overlay menu, this should fix the vanilla overlay appearing under PGC's
    if persistent._current_location == "classroom":
        hide screen hkb_overlay

    show black zorder JN_BLACK_ZORDER with Dissolve(1)
    show zom_cuddle closed closed zorder zom_cuddle.CUDDLE_ZORDER

    $ jnPause(1)
    play audio chair_out

    $ jnPause(1.5)
    play audio clothing_ruffle

    $ jnPause(1)

    hide black with Dissolve(1)

    if not zom_cuddle.SUKI.natsuki_has_cuddled:
        $ chosen_endearment = jn_utils.getRandomEndearment()

        show zom_cuddle tearing up
        $ jnPause(27)

        show zom_cuddle open open tears
        n "S-{w=0.2}sorry..."

        show zom_cuddle closed open tears
        n "I don't know why I'm getting so worked up."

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
        n "Y-{w=0.2}you can let me know when you wanna stop..."

        show zom_cuddle open open
        n "I might choose to keep you in my arms though."

    # This starts the cuddle session so we can track and record how long it took
    $ zom_cuddle.SUKI.session_start()

    # This stops a minute check from happening immediately
    # Now pending unlocks wont start the second we reach the main loop
    $ zom_cuddle.last_cuddle_minute_check = datetime.datetime.now()

    show screen zom_cuddle_headpats
    show zom_cuddle idle default
    # FALL THROUGH

label zom_cuddle_loop:
    # Shows our cuddle ui only if it isn't already shown
    if not renpy.get_screen("zom_cuddle_ui"):
        $ zom_cuddle.UI_MANAGER.show_ui()

    $ zom_cuddle.UI_MANAGER.set_buttons_enabled(True)
    
    #######################
    # TIME CHECKS         #
    #######################

    # Time checks, very similar to the ones in ch30 but with our own custom funcs instead
    python:
        _cuddle_now = datetime.datetime.now()

        if zom_cuddle.last_cuddle_minute_check.minute is not _cuddle_now.minute:
            zom_cuddle.MINUTE_CHECK._run_funcs()
            zom_cuddle.last_cuddle_minute_check = _cuddle_now

            if zom_cuddle.last_cuddle_minute_check.minute in (0, 15, 30, 45):
                zom_cuddle.QUARTER_HOUR_CHECK._run_funcs()

                if zom_cuddle.last_cuddle_minute_check.minute in (0, 30):
                    zom_cuddle.HALF_HOUR_CHECK._run_funcs()

        if zom_cuddle.last_cuddle_hour_check is not _cuddle_now.hour:
            zom_cuddle.HOUR_CHECK._run_funcs()
            zom_cuddle.last_cuddle_hour_check = _cuddle_now.hour

    #######################
    # HEADPAT LOGIC       #
    #######################

    # Headpats while cuddling! Because who could look at that face and *not* give her headpats :3
    $ current_mouse_position = renpy.get_mouse_pos()
    $ config.mouse = {"default": [("mod_assets/extra/headpats/headpats_active_cursor.png", 24, 24)]} if zom_cuddle._cursor_in_active_area else None

    if zom_cuddle._cursor_in_active_area and zom_cuddle._get_mouse_position_changed():
        python:
            zom_cuddle.SUKI.set_active_headpats(True)
            global _last_mouse_position
            zom_cuddle._no_headpats_count = 0
            zom_cuddle._last_mouse_position = current_mouse_position

        play audio headpat
        show zom_cuddle_headpats_popup at zom_cuddle_yoffset zorder zom_cuddle.HEADPAT_ZORDER
        show zom_cuddle headpats active
        $ jnPause(0.75)
        hide zom_cuddle_headpats_popup

    # If the mouse position has not changed or is not in the active area, we increment _no_headpats_count
    # Why is _no_headpats_count outside the SUKI class, who coded this shit
    # (spoiler alert, it was me)
    elif zom_cuddle.SUKI.headpats_active:
        $ zom_cuddle._no_headpats_count += 1

        if zom_cuddle._no_headpats_count == 1:
            show zom_cuddle headpats inactive

        elif zom_cuddle._no_headpats_count >= 8:
            $ zom_cuddle.SUKI.set_active_headpats(False)
            show zom_cuddle idle default
            
    $ jnPause(1)
    jump zom_cuddle_loop

label zom_cuddle_menu:
    $ zom_cuddle.UI_MANAGER.hide_ui()
    $ zom_cuddle.UI_MANAGER.set_buttons_enabled(False)
    $ zom_cuddle.SUKI.set_active_headpats(False)

    $ config.mouse = None

    $ chosen_tease = jn_utils.getRandomTease()

    show zom_cuddle idle wait
    menu:
        n "...{w=0.5}Is everything alright...?"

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
                        n "Now hold me tighter already,{w=0.2} [chosen_tease]."

                        return

                    "Sorry, I can't right now.":
                        show zom_cuddle open closed
                        n "F-{w=0.2}fine."

                        show zom_cuddle open cat
                        n "But you're holding me for twice as long next time."

            elif (random.choice([True, False])):
                show zom_cuddle open pursed
                n "Already?"

                show zom_cuddle closed pursed
                n "..."

                show zom_cuddle open pursed
                n "F-{w=0.2}fine,{w=0.5}{nw}"

                show zom_cuddle open cat
                extend " just let me know when you want to hold me again,{w=0.5}{nw}"

                show zom_cuddle closed cat
                extend " you dummy."

            else:
                show zom_cuddle open pursed
                n "Awee-{w=0.5}{nw}"

                show zom_cuddle open open
                extend " fine."

                show zom_cuddle open cat
                n "I'll miss your warmth..."

            jump zom_cuddle_end

        "I love you!":
            call zom_cuddle_love_you

        "Nothing.":
            $ tsundere_descriptor = random.choice([
                None,
                "Hmph.",
                "Mmm.",
                "Mm-hmm.",
                "...Meanie.",
                "That's better.",
                "...{w=0.5} That's what I thought.",
                "Good.{w=0.75} I'm not done.",
                "Just checking...",
                "That's what I like to hear."
            ])

            if tsundere_descriptor is not None:
                show zom_cuddle open cat
                n "[tsundere_descriptor]"

    show zom_cuddle idle default

    return

label zom_cuddle_love_you:
    $ random_response_index = random.randint(0, 3)
    $ chosen_endearment = jn_utils.getRandomEndearment()
    $ meaning_descriptor = random.choice([
        "You mean the world to me.",
        "This means everything to me.",
        "This...{w=0.5} means a lot to me.",
        "You mean so much to me.",
        "You mean everything to me."
    ])

    if random_response_index == 0:
        show zom_cuddle open open
        n "I love you too,{w=0.2} [chosen_endearment]!"

        show zom_cuddle closed closed
        n "[meaning_descriptor]"

    elif random_response_index == 1:
        show zom_cuddle open closed
        n "[player]..."

        show zom_cuddle closed open tears
        n "I...{w=0.2} love you.{w=0.5}{nw}"

        show zom_cuddle open closed tears
        extend " So much."

        show zom_cuddle closed closed
        n "[meaning_descriptor]"

    elif random_response_index == 2:
        show zom_cuddle closed cat
        n "Ehehe."

        show zom_cuddle open open
        n "Love you too,{w=0.2} [chosen_endearment]~!"

    else:
        show zom_cuddle open open
        n "Love you too,{w=0.2} [player]~!"

        show zom_cuddle open closed
        n "And...{w=0.75}{nw}"

        show zom_cuddle closed closed
        extend " Thanks."

        show zom_cuddle open pursed
        n "F-{w=0.2}for cuddling with me..."

    return

label zom_cuddle_kiss:
    # Disable the buttons so they can't be clicked mid-dialogue
    $ zom_cuddle.UI_MANAGER.set_buttons_enabled(False)
    $ zom_cuddle.SUKI.set_active_headpats(False)

    $ config.mouse = None

    # We increment the kiss count here, since this label is left early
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
    # isn't repetitive
    if random_kiss_sound == 0:
        play audio "mod_assets/sfx/zom_cuddle/kiss_high.ogg"

    elif random_kiss_sound == 1:
        play audio "mod_assets/sfx/zom_cuddle/kiss_low.ogg"

    else:
        play audio kiss

    # Here we re-enable the kiss button to be clicked again if she has been kissed 5 or less times
    # in this consecutive kiss run
    $ jnPause(0.2)
    if zom_cuddle.SUKI.consecutive_kisses_this_run <= 6:
        $ zom_cuddle.UI_MANAGER.set_kiss_enabled(True)

    # After two seconds have passed without the button being pressed,
    # we disable the button and finish the label
    $ jnPause(2)

    $ zom_cuddle.UI_MANAGER.set_kiss_enabled(False)

    # 1/3 chance for Natsuki to kiss the player an extra time
    # This was previously uncapped, which means technically Natsuki could choose to kiss the player INFINITE times
    # REALLY FUNNY but obviously had to go XD
    $ kiss_chance = random.randint(0, 2)
    if kiss_chance == 0 and zom_cuddle.SUKI.consecutive_kisses_this_run <= 10:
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

    # We need to jump here since this label is reached via a jump, nothing to return to
    show zom_cuddle idle default
    jump zom_cuddle_loop

label zom_cuddle_end:
    hide screen zom_cuddle_headpats
    $ zom_cuddle.UI_MANAGER.set_buttons_enabled(False)
    $ zom_cuddle.UI_MANAGER.hide_ui()

    show black zorder JN_BLACK_ZORDER with Dissolve(1)
    hide zom_cuddle

    # This ends the cuddle session and updates our persistent variables
    $ zom_cuddle.SUKI.session_end()

    $ jnPause(1)

    n "Let me just change real quick..."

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

    # PGC uses a different overlay menu, this should fix the vanilla overlay appearing under PGC's
    if persistent._current_location == "classroom":
        show screen hkb_overlay

    $ Natsuki.calculatedAffinityGain()

    $ Natsuki.resetLastTopicCall()
    $ Natsuki.resetLastIdleCall()
    jump ch30_loop

label zom_cuddle_kiss_unlock:
    $ zom_cuddle.UI_MANAGER.set_buttons_enabled(False)
    $ zom_cuddle.SUKI.set_active_headpats(False)

    $ player_initial = jn_utils.getPlayerInitial()

    show zom_cuddle open pursed
    n "H-{w=0.2}hey..."

    show zom_cuddle closed pursed
    n "..."

    show zom_cuddle open pursed
    n "[player_initial]-{w=0.2}[player]?"

    $ jnPause(2.5)

    show zom_cuddle open cat
    n "...{w=0.75}I'm just gonna go for it."

    show zom_cuddle closed pursed
    $ jnPause(1)

    show black zorder JN_BLACK_ZORDER with Dissolve(1)
    $ jnPause(1)

    play audio kiss
    $ jnPause(1)

    show zom_cuddle closed closed tears
    hide black with Dissolve(1.25)
    $ jnPause(1)

    show zom_cuddle open closed tears
    n "I...{w=0.75} know we've already kissed before."

    show zom_cuddle open open tears
    n "But,{w=0.5} when you are this close to me..."

    show zom_cuddle open closed tears
    n "I don't know.{w=0.5} It feels...{w=1}{nw}"

    show zom_cuddle closed closed tears
    extend " different."

    show zom_cuddle open closed
    n "I love you [player]."

    show zom_cuddle closed cat
    n "Feel free to kiss me anytime."

    $ zom_cuddle.SUKI.set_kiss_unlocked()

    show zom_cuddle idle default
    return

# Man, I just keep stealing vanilla code, huh
# (Sorry, its the easiest way to have my own custom dialogue and animations,
# while ALSO killing that damn music player)
label zom_cuddle_music_menu:
    $ zom_cuddle.UI_MANAGER.hide_ui()
    $ zom_cuddle.UI_MANAGER.set_buttons_enabled(False)
    $ zom_cuddle.SUKI.set_active_headpats(False)

    $ config.mouse = None

    # If we somehow get to this label with an active music playlist, return
    if "jn_music_playlists" in globals():
        if jn_music_playlists.active:
            return

    python:
        success = False

        if not jn_utils.createDirectoryIfNotExists(jn_custom_music.CUSTOM_MUSIC_DIRECTORY):
            custom_music_options = [jn_custom_music.JNCustomMusicSelectionOption(
                display_prompt=music_file[0].split(".")[0],
                option_type=jn_custom_music.JNMusicOptionTypes.custom,
                file_name=music_file[0]
            ) for music_file in jn_utils.getAllDirectoryFiles(
                path=jn_custom_music.CUSTOM_MUSIC_DIRECTORY,
                extension_list=jn_utils.getSupportedMusicFileExtensions()            
            )]
            custom_music_options.sort()

            # Add random option if we have more than one potential track for Nat to pick
            if len(custom_music_options) > 1:
                custom_music_options.insert(0, jn_custom_music.JNCustomMusicSelectionOption(
                    display_prompt="You pick!",
                    option_type=jn_custom_music.JNMusicOptionTypes.random,
                    file_name=None
                ))

            # Add the clubroom daytime music
            custom_music_options.insert(1, jn_custom_music.JNCustomMusicSelectionOption(
                display_prompt="Strawberry daydream",
                option_type=jn_custom_music.JNMusicOptionTypes.bgm,
                file_name="strawberry_daydream.ogg"
            ))

            # Add the clubroom nighttime music
            custom_music_options.insert(2, jn_custom_music.JNCustomMusicSelectionOption(
                display_prompt="Stars that shimmer",
                option_type=jn_custom_music.JNMusicOptionTypes.bgm,
                file_name="stars_that_shimmer.ogg"
            ))

            # Add the classic music
            custom_music_options.insert(3, jn_custom_music.JNCustomMusicSelectionOption(
                display_prompt="Just Natsuki",
                option_type=jn_custom_music.JNMusicOptionTypes.bgm,
                file_name="just_natsuki.ogg"
            ))

            # Add the space classroom (Act 3) music
            custom_music_options.insert(4, jn_custom_music.JNCustomMusicSelectionOption(
                display_prompt="Space classroom",
                option_type=jn_custom_music.JNMusicOptionTypes.bgm,
                file_name="space_classroom.ogg"
            ))

            # Add holiday music if unlocked
            if persistent._jn_event_completed_count > 0 and Natsuki.isNormal(higher=True):
                custom_music_options.insert(4, jn_custom_music.JNCustomMusicSelectionOption(
                    display_prompt="Vacation!",
                    option_type=jn_custom_music.JNMusicOptionTypes.bgm,
                    file_name="vacation.ogg"
                ))

            custom_music_options.append(jn_custom_music.JNCustomMusicSelectionOption(
                display_prompt="Default",
                option_type=jn_custom_music.JNMusicOptionTypes.location,
                file_name=None
            ))
            custom_music_options.append(jn_custom_music.JNCustomMusicSelectionOption(
                display_prompt="No music",
                option_type=jn_custom_music.JNMusicOptionTypes.no_music,
                file_name=None
            ))

            success = True

    if not success:
        show zom_cuddle open pursed
        n "Hey,{w=0.2} [player]?{w=0.3} Something went wrong,{w=0.2} I can't see the music."

        show zom_cuddle open cat
        n "See if you can take a look at the music folder when you get a chance!"

        return

    else:
        $ chosen_quip = renpy.substitute(random.choice([
            "You wanna put something else on?{w=0.2} You got it!",
            "You better play something good,{w=0.2} [player]!",
            "You wanna play something?{w=0.2} Sure!",
            "Some different music?{w=0.2} {i}Now{/i} we're talking!",
            "Another track?{w=0.2} Sure thing!",
            "You wanna play something else?{w=0.2} Go for it!",
            "Huh?{w=0.2} What did you have in mind,{w=0.2} [player]?"
        ]))

        show zom_cuddle open open
        n "[chosen_quip]"

    show zom_cuddle open closed
    call screen custom_music_menu(custom_music_options)

    if not _return:
        return

    if _return.option_type == jn_custom_music.JNMusicOptionTypes.no_music:
        $ music_quip = renpy.substitute(random.choice([
            "Just quiet for now,{w=0.2} huh?",
            "Not in the mood,{w=0.2} [player]?{w=0.2} No worries!",
            "'Kay!{w=0.2} I'll just turn that off...",
            "Alright!{w=0.2} Let me get that for you real quick...",
            "Sure thing!{w=0.2} Let me just get that for you...",
            "No worries!{w=0.2} Just give me a sec...",
        ]))
        show zom_cuddle open open
        n "[music_quip]"

        show zom_cuddle open closed
        $ music_title = "No music"

        stop music fadeout 2
        $ jnPause(2)

        show zom_cuddle open open
        n "There you go, [player]!{w=2}{nw}"
        
        if persistent.jn_random_music_enabled:
            # Stop playing random music, if enabled
            $ persistent.jn_random_music_enabled = False
            n "Oh{w=0.2}-{w=0.50}{nw}" 

            show zom_cuddle open cat
            extend " and I'll stop switching around the music too.{w=2}{nw}"

    elif _return.option_type == jn_custom_music.JNMusicOptionTypes.random:

        $ available_custom_music = jn_utils.getAllDirectoryFiles(
            path=jn_custom_music.CUSTOM_MUSIC_DIRECTORY,
            extension_list=jn_utils.getSupportedMusicFileExtensions()
        )

        # Play a random track
        $ chosen_question_quip = renpy.substitute(random.choice([
            "Oho?{w=0.2} You want me to pick?",
            "Huh?{w=0.2} You want me to choose something?",
            "Hmm?{w=0.2} You want me to pick?",
            "Oh?{w=0.2} You want me to choose something to play?",
            "Eh?{w=0.2} Is it my turn to pick?"
        ]))
        show zom_cuddle open open
        n "[chosen_question_quip]"

        $ chosen_answer_quip = renpy.substitute(random.choice([
            "Sure!",
            "Sure,{w=0.2} why not!",
            "Can do!",
            "Heh.{w=0.2} Leave it to me,{w=0.2} [player]!",
            "Ehehe.{w=0.2} About time too,{w=0.2} [player]!",
            "Okie-dokie,{w=0.2} [player]!",
            "Finally!{w=0.2} Ahaha.",
            "{i}Now{/i} we're talking!"
        ]))
        show zom_cuddle open cat
        n "[chosen_answer_quip]"

        show zom_cuddle open closed

        stop music fadeout 2
        $ jnPause(2)

        $ chosen_search_quip = renpy.substitute(random.choice([
            "Now,{w=0.2} let's see...",
            "Let me take a look...",
            "Alright,{w=0.2} what have we got...",
            "Oh!{w=0.2} How about this?",
            "Let's see here...",
            "Let's see..."
        ]))
        show zom_cuddle open pursed
        n "[chosen_search_quip]{w=2}{nw}"

        # If we have more than one track, we can make sure the new chosen track isn't the same as the current one
        if len(available_custom_music) > 1:
            $ music_title = random.choice(filter(lambda track: (jn_custom_music._now_playing not in track), available_custom_music))[0]
            $ renpy.play(filename=jn_custom_music.getMusicFileRelativePath(file_name=music_title, is_custom=True), channel="music", fadein=2)
            $ jnPause(2)

        $ chosen_done_quip = renpy.substitute(random.choice(jn_custom_music._NATSUKI_PICK_MUSIC_DONE_QUIPS))
        show zom_cuddle open open
        n "[chosen_done_quip]{w=2}{nw}"

        show zom_cuddle open closed

        $ jn_custom_music._now_playing = music_title
        $ renpy.notify("Now playing: {0}".format(jn_custom_music._now_playing.split(".")[0]))

    elif _return.option_type == jn_custom_music.JNMusicOptionTypes.location:
        $ music_quip = renpy.substitute(random.choice([
            "Whatever works,{w=0.2} huh?",
            "You got it!",
            "Well,{w=0.2} you're the boss!",
            "Just the usual,{w=0.2} huh?{w=0.2} Sure thing!",
            "Sure thing!{w=0.2} Just give me a sec...",
        ]))
        show zom_cuddle open open
        n "[music_quip]"

        show zom_cuddle open closed

        stop music fadeout 2
        $ jnPause(2)

        $ renpy.play(
            filename=jn_custom_music.getMusicFileRelativePath(
                file_name=main_background.location.getCurrentTheme(),
                is_custom=False),
            channel="music",
            fadein=2)

        $ chosen_done_quip = renpy.substitute(random.choice(jn_custom_music._NATSUKI_PICK_MUSIC_DONE_QUIPS))

        show zom_cuddle open open
        n "[chosen_done_quip]{w=2}{nw}"

        show zom_cuddle open closed

    elif _return is not None:
        show zom_cuddle open open
        n "You got it!{w=2}{nw}"

        show zom_cuddle open closed

        stop music fadeout 2
        $ jnPause(2)

        $ renpy.play(
            filename=jn_custom_music.getMusicFileRelativePath(
                file_name=_return.file_name,
                is_custom=_return.option_type == jn_custom_music.JNMusicOptionTypes.custom),
            channel="music",
            fadein=2)

        $ chosen_done_quip = renpy.substitute(random.choice(jn_custom_music._NATSUKI_PICK_MUSIC_DONE_QUIPS))
        show zom_cuddle open open
        n "[chosen_done_quip]{w=2}{nw}"

        show zom_cuddle open closed

        $ jn_custom_music._now_playing = _return.display_prompt
        $ renpy.notify("Now playing: {0}".format(_return.display_prompt))

    $ jn_custom_music._last_music_option = _return.display_prompt
    
    return

#########################
#                       #
# Rich Presence Support #
#                       #
#########################

init 999 python in zom_cuddle:

    import store

    # Import only if rich presence is installed, check for our modules first
    if (
        getattr(store, "zom_presence_extensions", None) is not None
        and getattr(store, "_fom_presence_config", None) is not None
    ):
        # Import for registering RPC functions
        from store import zom_presence_extensions as extensions

        # Only needed if you want config support
        from store import _fom_presence_config as config

    # Config support is overkill, but you can use this as an example if you
    # wish to add a config file to your submod

    # Our owned labels for this submod
    OWNED_LABELS = (
        "zom_cuddle_start",
        "zom_cuddle_loop",
        "zom_cuddle_menu",
        "zom_cuddle_love_you",
        "zom_cuddle_kiss",
        "zom_cuddle_consecutive_kiss",
        "zom_cuddle_end",
        "zom_cuddle_music_menu"
    )

    def get_cuddle_details_text(label):
        # Gets our cuddle config
        cuddle_config = config.get_config("cuddle")

        # Checks if we are currently in one of our cuddle labels
        if label in OWNED_LABELS:

            # If the config doesn't exist, we return the default value here
            if cuddle_config is None:
                return "Cuddling with their [rpc.natsuki_name]"

            # Checks the "enabled" bool from the cuddle config.
            if cuddle_config.get_bool("Presence", "Enabled"):

                # Return our details text from the config
                # Simply return a string if you don't want config support
                return cuddle_config.get_text("Cuddle", "Details")

        # Always return None if your conditions aren't met
        return None

    if getattr(store, "zom_presence_extensions", None) is not None:
        extensions.register_custom_function(
            callback = get_cuddle_details_text,
            presence_type = "details",
            priority = 100
        )

    def get_cuddle_large_image(label):
        cuddle_config = config.get_config("cuddle")

        if label in OWNED_LABELS:
            if cuddle_config is None:
                return "natsuki_cuddle_default"

            if cuddle_config.get_bool("Presence", "Enabled", True):

                # We use get_value instead of get_text here since this string isn't meant to be substituted
                return cuddle_config.get_value("Cuddle", "LargeImage")

        return None

    if getattr(store, "zom_presence_extensions", None) is not None:
        extensions.register_custom_function(
            callback = get_cuddle_large_image,
            presence_type = "large_image",
            priority = 100
        )

        

    

