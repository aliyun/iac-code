# 关联 AnalyticDB 集群与账号依赖

数仓版与湖仓版账号都必须指定 `DBClusterId`。跨引擎复用前先查[确认 AnalyticDB 账号适用边界](knowledge://clouds/aliyun/products/adb/adb-account-scope.md)。

## 复用已有集群还是同栈创建

- 复用已有集群是常见做法：集群 ID 由外部输入传入，账号资源的 `DBClusterId` 引用该输入。前提是集群确实存在，且形态与账号资源匹配——数仓版 MySQL 集群配 `ALIYUN::ADB::Account`，湖仓版集群配 `ALIYUN::ADBLake::Account`（[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account)、[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。模板本身不校验集群是否存在，形态或 ID 错误会在部署阶段暴露。
- 同栈创建集群时，用 `Ref` 或 `Fn::GetAtt` 引用集群 ID，ROS 自动建立依赖。先查集群资源的官方 schema，确认表达式能返回集群 ID。
- 账号资源不创建集群。同一集群的多个账号分别声明资源，共用同一集群 ID。

## 形态、引擎与账号类型的组合

- `DBClusterId` 是两类账号资源的必填依赖，指向目标集群；湖仓版还须用 `Engine` 表达目标引擎，数仓版没有 `Engine` 属性。
- `DBClusterId` 不支持原地更新，默认也不会自动替换账号。换集群或跨形态迁移见[变更 AnalyticDB 账号配置与换集群迁移](knowledge://clouds/aliyun/products/adb/adb-account-change.md)。
- 普通账号创建后仍需按产品权限模型授权；账号资源不包含数据库级授权项，也不负责创建 Spark 作业资源组或连接配置。

## 敏感输入与缺失约束

- 密码通过 `NoEcho: true` 参数传入，避免硬编码和回显。账号名与密码规则见[为 AnalyticDB 集群创建数据库账号](knowledge://clouds/aliyun/products/adb/adb-account.md)。必填参数省略 `Default`，仅在明确要求时写前端标记 `Required`（[ROS 参数属性说明](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 必填性、枚举、长度与字符约束在官方 schema 或产品文档中未覆盖时，不凭记忆或跨资源类比补齐；查询入口见目标资源 schema（[数仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account)、[湖仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- 集群资源自身的网络、规格、计费与可用区选择不在本页范围，用前查对应官方产品文档。
