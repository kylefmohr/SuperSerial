# SuperSerial
A dead-simple command-line utility designed to make it as easy as possible to connect to the most popular Arduino-compatible microcontrollers

This project was directly inspired by, and gets most of its ideas from the excellent [SimplySerial](https://github.com/fasteddy516/SimplySerial) project. I created this script as a way to bring the ease-of-use that SimplySerial offers over to macOS and Linux platforms.

# Usage
Run `pip3 install pyserial`, then download the `ss.py` file to a directory of your choosing. 

For maximum ease-of-use, I recommend adding an alias in your shell profile.

For example, I'm on macOS, so I added the following to the end of my `~/.zshrc` file:

```
alias ss="python3 /path/to/ss.py"
```

(change the path to match yours)
