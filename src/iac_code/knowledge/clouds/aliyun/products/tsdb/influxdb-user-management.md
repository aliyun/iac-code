# 管理 TSDB for InfluxDB 用户

本文覆盖 `ALIYUN::TSDB::InfluxDBUser` 的账号类型、数据库授权、敏感值、返回值与更新决策。

## 何时采用

- 已有 TSDB for InfluxDB 实例，需要为应用或人员创建数据库账号时使用本资源；不要为了创建账号而新建实例。
- 需要系统级管理能力时选择 `UserType: admin`；仅需访问指定数据库时选择 `UserType: normal`，并按最小权限授权。

## 账号输入与约束

- 必填输入为 `InstanceId`、`UserName`、`Password`、`UserType`。
- `InstanceId` 必须指向 TSDB for InfluxDB 实例。实例来自调用方时用 String 参数传入并确认引擎与环境；实例由同一栈创建时，也先确认引擎再建立用户依赖。
- `UserName` 长度 1–16，以小写英文字母开头，以小写英文字母或数字结尾，可包含小写英文字母、数字和下划线 `_`。
- `Password` 长度 8–32，须同时包含英文字母、数字和特殊字符。官方资源文档列出的特殊字符示例为 `!@#$%^*_+-=`；不要把示例字符集当作唯一白名单，也不要写入明文默认值。敏感密码宜由无默认值参数传入并设置 `NoEcho`，写法见 [ROS 参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- `UserType` 可取 `normal`（普通用户）或 `admin`（管理员），权限边界不同，不要互相替代。

## 数据库授权

- `DatabasePermissions` 为可选列表，仅 `UserType: normal` 时配置；`admin` 不要指定。
- 每个列表项包含 `DBName` 与 `Permission`：`DBName` 长度 1–64，以小写英文字母开头，以小写英文字母或数字结尾，可包含小写英文字母、数字和下划线 `_`；`Permission` 可取 `read`（读）、`write`（写）、`all`（读写）。
- 该属性在资源 schema 中为 List。若调用方提供整份授权列表，可用 Json 类型 ROS 参数承载并原样引用；`DBName`、`Permission` 是列表项字段，不是资源顶层属性。
- 仅授予实际需要的数据库权限；管理员账号不要再叠加库级授权。

## 返回值与更新

- 可用 `Fn::GetAtt` 返回 `InstanceId`、`UserName`、`UserType`。
- 官方资源表标记 `InstanceId`、`UserName` 为不可更新，`Password`、`UserType`、`DatabasePermissions` 允许更新。变更前先确认官方语义，不要假定既有权限自动迁移。
- 本页不验证账号权限、实例状态、数据库存在性或运行时连通性。

## 官方资料

- [ALIYUN::TSDB::InfluxDBUser ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)
