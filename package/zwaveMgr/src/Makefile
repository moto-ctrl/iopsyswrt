SRC_DIR := ./src
OBJ_DIR := ./obj
SRC_FILES := $(wildcard $(SRC_DIR)/*.cpp)
OBJ_FILES := $(patsubst $(SRC_DIR)/%.cpp,$(OBJ_DIR)/%.o,$(SRC_FILES))

INCLUDES := -I/usr/local/include/openzwave
LDFLAGS  := -lopenzwave -lpthread
CPPFLAGS :=  $(INCLUDES)

ZWaveManager: $(OBJ_FILES)
	g++ -o $(OBJ_DIR)/$@ $^ $(LDFLAGS)

$(OBJ_DIR)/%.o: $(SRC_DIR)/%.cpp
	g++ $(CPPFLAGS) -c -o $@ $<

clean:
	rm $(OBJ_FILES)
