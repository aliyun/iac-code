# 云数据库 SelectDB 版

云数据库 SelectDB 版是实时数据仓库 SelectDB 在阿里云上的全托管服务，用于满足海量数据分析需求。产品能力与控制台操作见[云数据库 SelectDB 版产品指南](https://help.aliyun.com/zh/selectdb/)。

需要通过 ROS 创建并管理单个实例时，使用 `ALIYUN::SELECTDB::DBInstance`。属性、条件约束和输出以 [ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)及当前 `GetResourceType` 为准，不要从其他数据库或 SelectDB 资源类型类推。

## 核心选型

- **复用网络还是同栈创建**：已有 VPC 和交换机由其他栈或流程管理时，直接提供 `VpcId`、`VSwitchId`、`ZoneId`；需要统一编排时，可在同栈声明网络资源并引用其标识。两种方式都要确认交换机属于目标 VPC，且交换机所在可用区与 `ZoneId` 一致，详见[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)。
- **按量付费还是包年包月**：`ChargeType` 支持 `Postpaid` 和 `Prepaid`。`Period` 与 `UsedTime` 仅在 `Prepaid` 时生效且必填，包年与包月的合法时长集合不同，不能按整体范围 1–12 任选；按量付费不配置这两项。预付费创建报错先核对计费组合，再查网络与规格。合法组合表与排查顺序见[计费与购买时长](knowledge://clouds/aliyun/products/selectdb/create-instance.md)。
- **规格、版本与缓存**：`DBInstanceClass` 应通过 SelectDB API `DescribeAllDBInstanceClass` 查询最新规格，再确认目标地域、可用区和版本组合是否可售。`EngineVersion` 必须显式提供；`CacheSize` 是范围 100–4000 的必填整数，现有资料未注明其单位。来源差异和查询边界见[规格、缓存与引擎版本](knowledge://clouds/aliyun/products/selectdb/create-instance.md)。
- **初始访问与结果引用**：密码、白名单和连接地址按需配置；实例 ID 与 VPC 连接地址通过输出属性获取。具体规则见[配置 SelectDB 访问与连接](knowledge://clouds/aliyun/products/selectdb/configure-access.md)。

## 关键约束与验证边界

`Properties` 下的 `CacheSize`、`ChargeType`、`DBInstanceClass`、`EngineVersion`、`VpcId`、`VSwitchId`、`ZoneId` 均为创建必填项。`Engine` 是可选数据库类型，不要与必填的 `EngineVersion` 混淆；访问属性和治理字段也不应为补齐配置而随意赋值。

已核实的 `Fn::GetAtt` 输出为 `DBInstanceId` 和 `VpcConnectionString`。输入属性 `ConnectionString` 不是输出，资源 `Ref` 的返回值也不能在未经当前 schema 确认时假定为实例 ID。输出引用的资源逻辑 ID 以调用方明确指定的为准，参数命名与 `Fn::GetAtt` 目标须与之一致，判定规则见[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)。

本地 JSON 解析、字段及引用检查只支持语法和静态结构结论，不等同于 ROS `ValidateTemplate`，也不能证明网络关系、规格库存、权限、配额、部署结果或运行时连接正常。需要云端结论时，应依据实际查询或校验结果，不把文档阅读当作云端验证。

## 相关导航

- [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：通用模板结构与条件写法。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数关联、标签、分组及敏感参数规则。
- [阿里云产品知识导航](knowledge://clouds/aliyun/products/index.md)
