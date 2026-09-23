# BaseDO逻辑删除依赖核对

2026-09-19只读核对：CC gradle.properties声明WOTU_VERSION=1.0.0.1-zhcai-SNAPSHOT；本地缓存同版本BOM将wotu-data-mybatis-starter解析为同版本；infra声明该starter。当前本地JAR的BaseDO字节码中isDelete字段含RuntimeVisibleAnnotations: com.baomidou.mybatisplus.annotation.TableLogic，TableField fill=INSERT_UPDATE。

- 本地JAR：/Users/liyang/.gradle/caches/modules-2/files-2.1/com.jzt.wotu/wotu-data-mybatis-starter/1.0.0.1-zhcai-SNAPSHOT/92fde930f2539ebf08de36852a3d6b961a8e9c2c/wotu-data-mybatis-starter-1.0.0.1-zhcai-SNAPSHOT.jar
- SHA256：ead1874990da0dc12efbb4592e4b729060561d3967208697912c5e781d925118
- 读取方式：JDK11 javap -private -v，限定BaseDO类。

这支持当前依赖定义下继承BaseMapper删除走逻辑删除；不是本轮真实数据库SQL执行或部署依赖版本确认。已有黑名单集成测试定义也断言旧行is_delete=1，本轮仅阅读，未运行。
