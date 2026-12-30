pub fn command() -> std::process::Command {
    use std::process::Command;
    let launchers: [(&str, &[&str]); 3] = [("python3", &[]), ("python", &[]), ("py", &["-3"])];
    let override_path = std::env::var_os("SCRIBE_PYTHON");
    let (program, args) = match override_path.as_deref() {
        Some(program) => (program, &[][..]),
        None => {
            let (program, args) = launchers.into_iter().find(|(program, args)| {
                Command::new(program).args(*args)
                    .args(["-c", "import sys; sys.exit(sys.version_info[0] != 3)"]).output()
                    .is_ok_and(|output| output.status.success())
            }).expect("bundled art requires Python 3; set SCRIBE_PYTHON or install python3, python, or py -3");
            (program.as_ref(), args)
        }
    };
    let mut command = Command::new(program);
    command.args(args);
    command
}
