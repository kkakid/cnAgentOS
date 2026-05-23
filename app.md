│  app.md （本文件，说明整个项目的目录结构以及文件归属，是指导AI完成开发的重要框架性帮助文件）
│  app.py （整个程序的主入口，采用tornado框架构建实现，MVC三层经典架构）
│  test.py （程序单元测试用脚本文件，主要用于模块/包/方法的测试，可以写入一些临时性的测试用例）
│  
├─app （整个项目的主包）
│  │  __init__.py
│  │  
│  ├─controllers （MVC中的控制层模块）
│  │  │  auth.py  （鉴权有关的控制方法，涉及登录、注册、退出）
│  │  │  base.py （控制层 公共基类，提供统一的登录状态获取逻辑，供其他Handler
│  │  │  home.py
│  │  │  __init__.py
│  │  │  
│  │  └─__pycache__
│  │          auth.cpython-312.pyc
│  │          base.cpython-312.pyc
│  │          home.cpython-312.pyc
│  │          __init__.cpython-312.pyc
│  │          
│  ├─models （业务与数据模型层）
│  │  │  db.py （sqlite数据库访问层 [model] ，后续可在此拓展兼容，mysql、pgsql等数据库访问逻辑）
│  │  │  user.py （对应用户相关的model）
│  │  │  __init__.py
│  │  │  
│  │  └─__pycache__
│  │          db.cpython-312.pyc
│  │          user.cpython-312.pyc
│  │          __init__.cpython-312.pyc
│  │          
│  ├─static （view中的静态资源）
│  │  ├─css （样式）
│  │  │      base.css （基础公共样式）
│  │  │      
│  │  └─js （js脚本）
│  │          base.js （基础公共脚本）
│  │          
│  ├─templates （view视图）
│  │      base.html （基础模板）
│  │      index.html （后台首页）
│  │      login.html （登录页）
│  │      register.html （注册页模板）
│  │      
│  └─__pycache__
│          app.cpython-312.pyc
│          __init__.cpython-312.pyc
│          
├─database （sqlite数据库目录，用于存放sqlite文件，或者sql脚本文件）
│      app.db （当前自动创建的sqlite数据库，通过init_db() 在启动时检查创建）
│      
└─venv （python3.12下的创建的venv空间，语法python -m venv venv ，后续开发、运行启动需要在此空间中完成）
  
