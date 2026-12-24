# 配置 SelectDB 访问与连接

本专题适用于 `ALIYUN::SELECTDB::DBInstance` 创建时的初始访问配置和创建后的连接信息引用。完整约束与更新支持见 [ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)；产品入口与专题路由见[云数据库 SelectDB 版](knowledge://clouds/aliyun/products/selectdb/selectdb.md)。

## 初始账号与密码

`AccountPassword` 是可选实例登录密码属性；资源定义说明当前账号名只能为 `admin`。当前资源 schema 的 `AllowedPattern` 为：

```text
^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[!@#$%^&*()_+-=]).{8,32}$
```

该表达式要求长度 8–32 位并同时包含小写字母、大写字母、数字和指定特殊字符；资源定义页中文描述写“至少三种”，不要在两者之间自行发明第三套规则，模板校验以当前 schema 为准，实际报错以官方定义和返回信息为准。真实密码不要留档；通过参数传入时按 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)使用 `NoEcho`。

## IP 白名单与连接地址

`SecurityIPList` 是可选默认 IP 白名单，列表项为 string，整体长度 1–1000；该长度不是单个字符串长度，也不代表可绕过其他网络或权限检查。仅加入实际访问来源，未要求时不填宽泛来源。

`ConnectionString` 是创建资源时的可选输入属性。既有实例的白名单变更或运行时访问故障，结合[阿里云产品指南](https://help.aliyun.com/zh/selectdb/)排查，而不是仅检查 ROS 语法。

## 输出与更新边界

创建输出属性 `DBInstanceId`、`VpcConnectionString` 的清单、`Fn::GetAtt` 引用写法，以及创建输出与只读查询返回字段的区分，只在[配置 SelectDB 实例约束与生效条件](knowledge://clouds/aliyun/products/selectdb/configure-instance.md)的「输出与条件创建」记录，本页不重复。本页的 `ConnectionString` 是创建时的可选输入，不要与输出 `VpcConnectionString` 混用。创建时支持密码、白名单或连接属性，不等于这些属性支持通过 ROS 原地更新；逐属性判定、产品侧途径与更换实例迁移决策见[迁移 SelectDB 实例配置并保护既有实例](knowledge://clouds/aliyun/products/selectdb/migrate-configuration.md)。连接失败与本地校验边界见[SelectDB 实例常见故障与配置排查](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)。
