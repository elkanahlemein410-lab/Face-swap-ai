def run() -> None:
    parse_args()

    if not pre_check():
        return

    for frame_processor in get_frame_processors_modules(
        modules.globals.frame_processors
    ):
        if not frame_processor.pre_check():
            return

    limit_resources()

    if modules.globals.headless:
        start()
    else:
        import modules.ui as ui
        window = ui.init(start, destroy)
        window.mainloop()
