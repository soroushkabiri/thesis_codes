import sys
if sys.prefix == '/usr':
    sys.real_prefix = sys.prefix
    sys.prefix = sys.exec_prefix = '/home/soroush/thesis_code/thesis_code_gazebo/install/comp_pkg'
