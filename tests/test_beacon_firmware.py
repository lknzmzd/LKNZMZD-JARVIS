"""Run the downloadable sketch with synthetic time, UART, heap and RGB pins."""
from pathlib import Path
import shutil
import subprocess

import pytest


@pytest.mark.skipif(not shutil.which("g++") or not shutil.which("node"),reason="requires g++ and Node")
def test_beacon_protocol_and_deadline(tmp_path):
    source=subprocess.check_output(
        ["node","-e","process.stdout.write(require('./static/electronics_workbench.js').BEACON_SKETCH)"],
        cwd=Path(__file__).resolve().parents[1], text=True, timeout=15)
    (tmp_path/"Arduino.h").write_text(r"""
#include <cassert>
#include <cstdint>
#include <cctype>
#include <cstdio>
#include <cstring>
#include <string>
#define CONFIG_IDF_TARGET_ESP32C3 1
uint32_t clockMs=0, rgb=0;
uint32_t millis(){return clockMs;}
void delay(unsigned){}
void rgbLedWrite(uint8_t pin, int r,int g,int b) {
    assert(pin==8);
    rgb=(r<<16)|(g<<8)|b;
}
struct {unsigned getFreeHeap(){return 200000;}} ESP;
struct {
    std::string input,output;
    void begin(unsigned baud){assert(baud==115200);}
    bool available(){return !input.empty();}
    int read(){int b=input.front();input.erase(0,1);return b;}
    template<class... T> void printf(const char *fmt,T... args) {
        char buf[128];std::snprintf(buf,sizeof(buf),fmt,args...);output+=buf;
    }
} Serial;
""")
    (tmp_path/"esp_arduino_version.h").write_text("#define ESP_ARDUINO_VERSION_MAJOR 3\n")
    program=tmp_path/"test.cpp"
    program.write_text(source+r"""
void run(std::string input){
    Serial.input=input;
    while(Serial.available()) loop();
}
int main(){
    setup();
    assert(rgb==0);
    run("J1 01234567 ROTATE\nJ1 x1234567 AMBER\nJ1 01234567 GREEN\r\n");
    run(std::string(80,'X')+"J1 01234567 CYAN\n");
    assert(rgb==0 && Serial.output.empty());
    run("J1 01234567 PING\nJ1 01234567 GR");
    assert(rgb==0 && Serial.output=="J1 ACK 01234567 PING\n");
    run("EEN\n");
    assert(rgb==0x001000);
    clockMs=500;loop();
    assert(Serial.output.find("J1 C3M1 500 200000 1\n")!=std::string::npos);
    clockMs=2999;run("J1 98765432 CYAN\n");
    assert(rgb==0x001000 && Serial.output.find("ACK 98765432")==std::string::npos);
    clockMs=3000;loop();assert(rgb==0);
    run("J1 01234567 AMBER\n");assert(rgb==0x110700);
    run("J1 01234567 OFF\n");assert(rgb==0);
    clockMs=0xfffffff0;run("J1 12345678 CYAN\n");assert(rgb==0x000c10);
    clockMs+=3000;loop();assert(rgb==0);
}
""",encoding="utf-8")
    exe=tmp_path/"test-beacon.exe"
    subprocess.run(["g++","-std=c++17","-I",str(tmp_path),str(program),"-o",str(exe)],check=True,timeout=45)
    subprocess.run([str(exe)],check=True,timeout=5)
