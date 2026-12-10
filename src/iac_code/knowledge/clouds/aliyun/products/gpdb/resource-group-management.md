# 在既有实例上创建资源组

[返回 GPDB 产品入口](knowledge://clouds/aliyun/products/gpdb/gpdb.md)

本专题说明何时用 `ALIYUN::GPDB::DBResourceGroup` 在既有 AnalyticDB PostgreSQL 实例上创建资源组，如何传入配置对象，以及与其他 GPDB 资源的依赖边界。它不创建实例，也不替代实例规格调整。

## 何时采用

- 实例已存在，且需要在 ROS 模板中声明实例内资源组，用于划分计算资源、隔离负载或设置配额时，使用本资源。
- 只需要创建访问身份或业务数据库时，使用[在既有实例上初始化账号与数据库](knowledge://clouds/aliyun/products/gpdb/account-database-initialization.md)中的资源；不要为了账号或数据库而引入资源组。
- 官方产品页说明 AnalyticDB 具备离线处理与在线分析的资源隔离能力。本资源是 ROS 层面的配置入口之一，但资源组与具体隔离策略、适用实例版本和实例侧生效方式的对应关系不在资源摘要覆盖范围内；采用前结合官方产品文档与目标实例状态确认。

## 依赖与资源关系

- 必填 `Properties.DBInstanceId` 指向已有实例。实例 ID 由调用方或同模板中能返回实例 ID 的资源提供；需要确认实例时可参考 Account 官方文档提示的 `DescribeDBInstances` 查询入口。
- 在官方属性覆盖范围内，本资源与 `ALIYUN::GPDB::Account`、`ALIYUN::GPDB::Database` 没有属性引用关系，不形成隐式依赖；三者引用同一实例只表示作用于同一实例。
- 若业务必须控制资源组与账号、数据库的先后顺序，应显式声明依赖；不要依赖资源排列顺序或“同产品资源”而默认添加依赖。

## 配置决策

依据 [`ALIYUN::GPDB::DBResourceGroup` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-dbresourcegroup)，必填 `DBInstanceId`、`ResourceGroupName`、`ResourceGroupConfig`。

- `ResourceGroupConfig` 是 map（JSON 对象），不是字符串、列表或 `Properties` 顶层的多个散字段。经参数传入时，参数类型应为 `Json`，并把 JSON 对象整体传入：

  ```json
  "ResourceGroupConfig": {"Ref": "<资源组配置Json参数>"}
  ```

- `ResourceGroupConfig` 的内部配置键、类型、必填性和取值范围在官方摘要中未覆盖。生成前查询 [`ALIYUN::GPDB::DBResourceGroup` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-dbresourcegroup)或 ROS `GetResourceType` 元数据；未确认的内部字段不要虚构，也不要把常见示例当作完整枚举或校验白名单。
- `ResourceGroupName` 官方摘要未给出命名模式或长度约束；有命名疑问时查询官方资源定义，不要套用 `ALIYUN::GPDB::Account` 的账号名规则。
- 官方摘要未列出本资源的全部可选属性。不要为“补齐字段”写入未核实字段；用户明确要求的字段也应在确认后使用。

## 返回值与边界

- `Fn::GetAtt` 输出仅 `ResourceGroupConfig`、`ResourceGroupName`。本资源输出不含 `DBInstanceId`；它是必填输入，但不能作为本资源的取属性目标。
- 可引用性以本资源官方输出列表为准，不要按 `Properties` 名称或 Account / Database 的输出列表类推。
- 资源组是否创建成功、配置是否实际生效，以 ROS 堆栈事件和官方实例侧查询为准；本页不承诺云端执行结果。
- 其他部署模式可能存在条件必填项；实例版本、存储模式或部署模式限制未覆盖时，先查询资源定义或 ROS `GetResourceType` 元数据，不要默认所有实例都适用同一配置。

## 官方来源

- [`ALIYUN::GPDB::DBResourceGroup` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-dbresourcegroup)
- [AnalyticDB 产品概览](https://help.aliyun.com/zh/analyticdb/)
- [GPDB 产品入口](knowledge://clouds/aliyun/products/gpdb/gpdb.md)
