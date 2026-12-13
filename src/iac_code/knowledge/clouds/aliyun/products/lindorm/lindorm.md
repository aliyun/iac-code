# 云原生多模数据库 Lindorm

Lindorm 是面向物联网、互联网、车联网等场景设计的云原生多模超融合数据库，一个实例内统一访问和融合处理宽表、时序、文本、对象、流、空间等多种数据，兼容 SQL、HBase/S3、TSDB、HDFS、Solr、Kafka 等标准接口，常用于日志、监控、账单、广告、社交、出行、风控等海量数据业务（[产品指南](https://help.aliyun.com/zh/lindorm/)）。

## 核心选型

- **新建还是复用**：栈内新建实例用 `ALIYUN::Lindorm::Instance`；复用栈外已有实例用 `DATASOURCE::Lindorm::Instances` 只读查询，不创建、不修改实例，避免重复建设。选型与容量见[创建 Lindorm 实例](knowledge://clouds/aliyun/products/lindorm/create-instance.md)，过滤与刷新策略见[查询 Lindorm 实例](knowledge://clouds/aliyun/products/lindorm/query-instances.md)。
- **存储路线先定**：云盘还是本地盘由 `DiskCategory` 决定，两条路线的容量属性、节点规格属性与条件必填项不同；先定路线再落值，取值枚举与配套约束见创建专题。
- **计费方式先定**：按量付费还是包年包月；包年包月另有购买时长配套必填项，合法组合见创建专题。
- **引擎按需组合**：宽表、时序、搜索、流、文件五类引擎按业务数据模型独立选配，用不到的引擎不配置；节点数量与规格约束见创建专题。
- **同栈先建后查**：查询同栈刚建的实例要经输出引用建立依赖，保证查询发生在创建完成后；查栈外已有实例不需要该依赖，做法见查询专题。

## 关键约束

- 创建实例必填 `DiskCategory`、`InstanceName`、`VpcId`（[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-lindorm-instance#concept-022e1f1)）。实例落在 VPC 内，依赖已有或同栈的 VPC/交换机资源；`VSwitchId`/`ZoneId` 在 schema 中为可选，常见做法显式指定以固定交换机与可用区，取值须与 VPC/地域规划一致。
- 冷存储、订阅周期、本地盘规格等条件属性只在选了对应路线时才配置，不主动补齐不需要的可选能力。
- ROS 属性名、必填性与输出以官方资源 schema 为准，不凭 API/SDK 参数名推断层级；专题中标注“常见示例”的取值不是完整枚举。
- **字段查证顺序**：先读本页与对应专题；未覆盖的字段（如多可用区、Serverless 等部署形态的创建侧属性组合）再查本页所附官方资源 schema 文档；仍不确定时用 ROS [`GetResourceType`](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) 查询目标资源类型的实时元数据，核对条件必填与枚举。在线查证失败时回退官方文档链接与专题已有结论继续工作，缺失细节留待核实，不凭猜测填写字段，也不据此判定资源不受支持。

## 资源与专题导航

| 资源类型 | 用途 | 输出（`Fn::GetAtt`） | 按需专题 |
| --- | --- | --- | --- |
| `ALIYUN::Lindorm::Instance` | 创建 Lindorm 实例 | `InstanceId`、`AuthInfos`、`JdbcUrlList` | [创建 Lindorm 实例](knowledge://clouds/aliyun/products/lindorm/create-instance.md) |
| `DATASOURCE::Lindorm::Instances` | 按条件查询已有实例 | `InstanceIds`、`Instances` | [查询 Lindorm 实例](knowledge://clouds/aliyun/products/lindorm/query-instances.md) |

- 补充选型：[Lindorm 多模能力与引擎选型](knowledge://clouds/aliyun/products/lindorm/lindorm-capabilities.md)、[存储、引擎与计费](knowledge://clouds/aliyun/products/lindorm/create-lindorm-instance.md)、[实例查询过滤与依赖](knowledge://clouds/aliyun/products/lindorm/query-lindorm-instances.md)。

## 官方文档

- 产品指南：https://help.aliyun.com/zh/lindorm/
- `ALIYUN::Lindorm::Instance` 属性与输出：https://help.aliyun.com/zh/ros/developer-reference/aliyun-lindorm-instance#concept-022e1f1
- `DATASOURCE::Lindorm::Instances` 属性与输出：https://help.aliyun.com/zh/ros/developer-reference/alibaba-cloud-data-source-resource-lindorm-instances
