ARCHS = arm64 arm64e
TARGET = iphone:clang:latest:14.0
INSTALL_TARGET_PROCESSES = Roblox

include $(THEOS)/makefiles/common.mk

LIBRARY_NAME = Lumen
Lumen_FILES = $(wildcard *.swift) Tweak.xm
Lumen_SWIFTFLAGS = -swift-version 5
Lumen_FRAMEWORKS = UIKit SwiftUI Foundation

include $(THEOS_MAKE_PATH)/library.mk
