# 关联 AnalyticDB 集群与账号依赖

本页是 [云原生数据仓库 AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的集群依赖专题，适用于 `ALIYUN::ADB::Account`（数仓版 MySQL 集群）与 `ALIYUN::ADBLake::Account`（湖仓版集群）。账号字段取值见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)；是否可跨引擎或跨形态复用见[确认 AnalyticDB 账号适用边界](knowledge://clouds/aliyun/products/adb/adb-account-scope.md)；存量变更与迁移保护见[变更 AnalyticDB 账号配置与换集群迁移](knowledge://clouds/aliyun/products/adb/adb-account-change.md)。

## 复用已有集群还是同栈创建

- 复用已有集群是常见做法：集群 ID 由外部输入传入，账号资源的 `DBClusterId` 引用该输入。前提是集群确实存在，且形态与账号资源匹配——数仓版 MySQL 集群配 `ALIYUN::ADB::Account`，湖仓版集群配 `ALIYUN::ADBLake::Account`（[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account)、[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。模板本身不校验集群是否存在，形态或 ID 错误会在部署阶段暴露。
- 同栈创建集群时，账号的 `DBClusterId` 引用同栈集群资源可返回集群 ID 的 `Ref` 或 `Fn::GetAtt` 表达式，由引用形成依赖；集群资源类型与可用输出不在本页范围，先查官方 schema 再写，不虚构类型或输出属性。
- 两种方式下账号资源都不创建集群，也不能脱离集群独立存在；同一集群下多个账号就是多个账号资源共用同一 `DBClusterId` 来源。

## 形态、引擎与账号类型的组合

- `DBClusterId` 是两类账号资源的必填依赖，指向目标集群；湖仓版还须用 `Engine` 表达目标引擎，数仓版没有 `Engine` 属性。
- 目标集群形态与账号资源不一致时，不能通过改账号属性弥补。跨形态迁移需要改用匹配的资源类型，并按[变更 AnalyticDB 账号配置与换集群迁移](knowledge://clouds/aliyun/products/adb/adb-account-change.md)保护授权与连接。
- 普通账号创建后仍需按产品权限模型授权；账号资源不包含数据库级授权项，也不负责创建 Spark 作业资源组或连接配置。

## 敏感输入与缺失约束

- 密码属敏感输入，应经参数传入并避免硬编码或回显；账号名与密码取值规则见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)。调用方要求必填参数时，参数保持无 `Default`；未点名 `Required` 时不要自动添加 `Required: true`，它只是控制台展示标记（[ROS 参数属性说明](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 必填性、枚举、长度与字符约束在官方 schema 或产品文档中未覆盖时，不凭记忆或跨资源类比补齐；查询入口见目标资源 schema（[数仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account)、[湖仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- 集群资源自身的网络、规格、计费与可用区选择不在本页范围，用前查对应官方产品文档。

## 易错边界

- 跨版本类比字段、必填性或输出：对照主入口核心选型与[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)，不凭名称相近补字段。
- 用账号资源代替集群资源，或假定创建账号会顺带创建集群。
- 把换集群当成改 `DBClusterId` 的原地更新：该属性不支持原地更新，默认也不会自动替换账号，存量业务迁移保护见[变更 AnalyticDB 账号配置与换集群迁移](knowledge://clouds/aliyun/products/adb/adb-account-change.md)。

本页只支撑离线产品与依赖判断，不宣称云端库存、权限或部署结果已验证。
