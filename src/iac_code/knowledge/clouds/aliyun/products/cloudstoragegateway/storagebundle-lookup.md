# 查询已有网关集群

返回[云存储网关产品入口](knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md)。本页组织两个只读数据源的选型与用法：单数 `DATASOURCE::CloudStorageGateway::StorageBundle` 查单个已知集群，复数 `DATASOURCE::CloudStorageGateway::StorageBundles` 查地域内集群列表。两者只查询、不创建集群；目标集群是否存在、查询权限是否足够只能在部署时确认。

## 选型：已知 ID 用单数，要集合用复数

- 已有集群 ID（调用方提供或上游输出），需要该集群的名称、描述、创建时间，或供 Gateway 引用：用单数类型。
- 不知道 ID，想盘点地域内集群或供下游挑选：用复数类型，取 `StorageBundleIds` 列表后再定位。
- 集群尚不存在、要同栈新建：用创建类资源 `ALIYUN::CloudStorageGateway::StorageBundle`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-storagebundle)），不是数据源。创建资源的输入输出说明见[产品入口的 StorageBundle 小节](knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md)；创建与只读查询的输出清单分别按各自官方定义核对，不要混用。

先定「单个已知集群」还是「集群集合」，再查所选类型的官方输出清单，最后写 `Fn::GetAtt`；不要先写表达式再反找属性，也不要跨类型套用属性名。

## 单数：输入与输出

官方定义见 [DATASOURCE::CloudStorageGateway::StorageBundle](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundle)。

- 输入 `Properties.StorageBundleId`（string，必填）：要查询的已有集群 ID，由调用方提供。
- 输入 `Properties.RefreshOptions`（string，可选）：栈更新时的刷新策略，官方枚举 `Always`/`Never`，完整语义见官方文档。
- 输出（`Fn::GetAtt`）：`CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName`。输出属性类型离线摘要未提供，需要时查官方 schema 或上方官方页。
- `StorageBundleId` 既是必填输入也是输出属性：输入写在 `Properties`，输出经 `Fn::GetAtt` 读取，层级不同，输出同名不代表可省略输入。

## 复数：输入与输出

官方定义见 [DATASOURCE::CloudStorageGateway::StorageBundles](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundles)。

- 唯一输入 `Properties.RefreshOptions`（string，可选）：中文资料记载 `Never`（默认，栈更新时不刷新）与 `Always`（栈更新时始终刷新）；不同文档版本对该枚举记载不一致（[国际站文档](https://www.alibabacloud.com/help/en/ros/developer-reference/datasource-cloudstoragegateway-storagebundles)曾出现其他取值），启用前以 ROS `GetResourceType` 返回的官方定义为准，不把任一版本当作校验白名单。
- 无必填输入，可使用空 `Properties` 直接查询。
- 输出 `StorageBundleIds`（List）：集群 ID 列表，可整体作为输出值，如 `{"Fn::GetAtt": ["<列表数据源逻辑ID>", "StorageBundleIds"]}`。
- 输出 `StorageBundles`（List）：集群详情列表，元素字段为 `Description`、`StorageBundleId`、`CreateTime`（秒级时间戳）、`StorageBundleName`，官方文档均列为 String。

## 刷新策略怎么选

希望每次栈更新都重读集群现状用 `Always`；接受首次查询结果、栈更新时不重新查询用 `Never`，此时查询结果可能不反映集群最新状态。`RefreshOptions` 本身可选，仅在需求明确要求时显式写入；参数化或条件化不放宽其枚举约束。

## 同栈依赖与条件化盘点

- 让 Gateway 挂到查到的集群：Gateway 的 `StorageBundleId` 经 `Fn::GetAtt` 引用本数据源的 `StorageBundleId` 输出，形成先查询后创建的隐式依赖（片段见[规划云上与本地网关部署](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)）；ID 已知且不需要详情时，也可由参数 `Ref` 直供，少声明一个数据源资源。
- 列表输出不能整体赋给 Gateway 的单值 `StorageBundleId`（string）：需要单个 ID 时改用单数数据源查询、由参数直供，或按 ROS 官方文档确认的列表元素选择方式处理，选取前确认列表非空及索引有效。
- 需要按参数取值启用或跳过查询时：数据源资源与引用其属性的输出挂同一 `Condition`，条件不成立时资源不创建、输出不评估，避免引用未创建的资源。条件语法按 ROS 官方 `Conditions`/`Fn::Equals` 定义执行。

## 易错边界

- 数据源不创建集群：查询不存在的集群会在部署期失败，离线 JSON 校验发现不了。
- `Fn::GetAtt` 只能以已声明的数据源逻辑 ID 为目标，不能对参数或伪参数取属性；输出属性不属于 `Properties`。
- 对复数类型取 `StorageBundleId`、对单数类型取 `StorageBundleIds` 都会引用错误，漏写或多写 `s` 同理；输出清单以各自类型的官方定义为准。
- 字段说明不完整或版本存疑时，用 ROS `GetResourceType`（`ResourceType` 传对应数据源类型）或上方官方页查证确认后再写入模板，不写未经核实的取值。
