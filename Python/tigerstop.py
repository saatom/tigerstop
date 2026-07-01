import sys
from time import time, sleep
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QDialog, QMainWindow, QPushButton, QDial, QListWidget, QListWidgetItem
from PyQt6.QtGui import QBrush, QColor, QKeyEvent
from PyQt6.uic import loadUi
import random
import math

from serial import Serial # is this really needed?
from serial.threaded import ReaderThread, Protocol
import serial
import os
import glob
import subprocess

batch = 1
itm = 1

scan_buffer = {}
debounce = 500 # Debounce length in millilseconds
deb = 0
units = 0 # 0 = mm, 1 = in
unitMult = 1 # Unit multiplier; 1 for mm, 1/25.4 for in
unitStr = "mm"
unitFmt = "%.2f" # Decimal places to show

glassstop = {}
screens = {}

# Set up devices

DEVICE_CRITERIA = { # USB identities for the calipers and tigerstop system
    'calipers': {
        'product_id': 'ea60',
        'vendor_id': '10c4'   # Silicon Labs
    },
    'tigerstop': {
        'product_id': '7523',
        'vendor_id': '1a86'   # QinHeng/CH340
    }
}

def goTo(loc):
    global unitFlag
    global lastPos
    lastPos = loc
    if units == 1:
        changeUnitsMm()
        time.sleep(2) # waits for unit change to happen
        unitFlag = 0 # set to indicate it's now in mm
    print(loc)
    tigerstop.write(bytes(('X' + str(loc) + '\n'),encoding='utf-8'))

def changeUnitsIn():
    global unitFlag
    unitFlag = 1
    tigerstop.write(bytes(('G' + '20' + '\n'),encoding='utf-8'))
    print("Changing units to in")
    
def changeUnitsMm():
    global unitFlag
    unitFlag = 0
    tigerstop.write(bytes(('G' + '21' + '\n'),encoding='utf-8'))
    print("Changing units to mm")

def changeCalLong():
    tigerstop.write(bytes(('M' + '78' + '\n'),encoding='utf-8'))
    print("Changing calibration longer")

def changeCalShort():
    tigerstop.write(bytes(('M' + '79' + '\n'),encoding='utf-8'))
    print("Changing calibration shorter")

def init():
    print(os.system('udevadm info $(ls /dev/ttyUSB*) | grep "DEVNAME\|ID_MODEL_ID"'))


# UI handling

class myDialog(QDialog):
    """myDialog."""
    def __init__(self, parent=None):
        super().__init__(parent)
        loadUi("testui2.ui", self)
        self.pushButton.clicked.connect(self.makeList)
        self.keyPressEvent(self.addScreen)
        self.nextButton.clicked.connect(self.nextLine)
        self.prevButton.clicked.connect(self.prevLine)
        self.unitsButton.clicked.connect(self.changeUnits)
        self.updateUnits()

    def changeUnits(self):
        global units
        units = not units
        self.updateUnits();
    def updateUnits(self):
        global unitMult
        global unitStr
        global unitFmt
        btn = self.unitsButton
        if units == 0:
            btn.setText("in / [mm]")
            unitMult = 1;
            unitStr = "mm"
            unitFmt = "%.2f"
        else:
            btn.setText("[in] / mm")
            unitMult = 1/25.4
            unitStr = "in"
            unitFmt = "%.3f"
        # Change the units of existing list entries
        lst = self.glassList
        for idx in range(0,lst.count()): # Update numbers
            print(idx)
            if idx in glassstop:
                itm = lst.item(idx)
                origText = itm.text().split('\t')
                print(origText, glassstop[idx], glassstop[idx]*2)
                itm.setText(origText[0] + "\t" + str(unitFmt % (glassstop[idx]*unitMult)) + " " + unitStr)

    def nextLine(self):
        currrow = self.glassList.currentRow()
        if currrow >= self.glassList.count()-1:
            currrow = self.glassList.count()-2
        self.glassList.setCurrentRow(currrow+1)

    def prevLine(self):
        currrow = self.glassList.currentRow()
        if currrow < 1:
            currrow = 1
        self.glassList.setCurrentRow(currrow-1)

    def makeList(self):
        global batch
        global itm
        global glassstop
        global unitFmt
        itm = itm + 1
        sliderVal = math.trunc((random.random() * 600 + 500)*100)/100
        lst = self.glassList
        origText = "[ " + str(batch) + "_" + str(itm) + " ]:"
        lst.addItem(origText + "\t" + str(unitFmt % (sliderVal*unitMult)) + " " + unitStr)
        num = lst.count()-1
        glassstop[num] = sliderVal
        lst.setCurrentRow(num)

    def addScreen(self):
        self.tabWidget.setCurrentIndex(1)

    def keyPressEvent(self, event):
        if type(event) == QKeyEvent:
            global scan_buffer
            global deb
            key = event.key()

            millis = int(time()*1000)
            #print(deb-millis)
            if len(scan_buffer) == 0:
                deb = millis + debounce
            if millis > deb:
                scan_buffer = {}
                deb = millis + debounce
                #print("Gone over time, resetting")

            scan_buffer[len(scan_buffer)] = event.text()

            if len(scan_buffer) == 4:
                newstr = "";
                for idx in range(0,len(scan_buffer)):
                    newstr = newstr + scan_buffer[idx]
                print(newstr)
                scan_buffer = {}

init()
app = QApplication(sys.argv)
win = myDialog()
win.show()
#win.showFullScreen()
sys.exit(app.exec())
