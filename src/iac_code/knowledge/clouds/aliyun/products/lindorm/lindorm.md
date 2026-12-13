# 云原生多模数据库 Lindorm

Lindorm 是阿里云面向物联网、互联网、车联网等场景的云原生多模数据库，支持宽表、时序、文本、对象、流、空间等多种数据的统一访问与融合处理，兼容 SQL、HBase/S3、TSDB、HDFS、Solr、Kafka 等标准接口（见[产品指南](https://help.aliyun.com/zh/lindorm/)）。一个实例内可按需组合宽表、时序、搜索、文件、流等引擎，并可选开通冷存储。本页面向用 ROS 模板新建 Lindorm 实例或查询已有实例的场景，给出 `ALIYUN::Lindorm::Instance` 与 `DATASOURCE::Lindorm::Instances` 的选型结论、资源依赖与易错边界；完整属性表与规格枚举见文中链接的官方资源文档。

## 资源选型与导航

| 资源类型 | 用途 | 输出属性（`Fn::GetAtt`） |
| --- | --- | --- |
| [`ALIYUN::Lindorm::Instance`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-lindorm-instance) | 新建并配置 Lindorm 实例 | `AuthInfos`、`InstanceId`、`JdbcUrlList` |
| [`DATASOURCE::Lindorm::Instances`](https://help.aliyun.com/zh/ros/developer-reference/alibaba-cloud-data-source-resource-lindorm-instances) | 只读查询已有实例，不创建资源 | `InstanceIds`、`Instances` |

常见故障与配置排查（计费方式条件联动、资源类型名写法、参数命名与绑定、输出引用、资料查询顺序）见专题：[Lindorm 实例计费与配置排查](knowledge://clouds/aliyun/products/lindorm/lindorm-billing-troubleshooting.md)。

## 新建实例：关键约束与选型（ALIYUN::Lindorm::Instance）

- 必填属性为 `DiskCategory`、`InstanceName`、`VpcId`；网络位置由 `VpcId`、`VSwitchId`、`ZoneId` 共同确定，依赖已有的 VPC、交换机与可用区，指定网络部署时须一并填写。`InstanceStorage` 为实例存储容量（GB），取值范围以官方文档为准。
- 属性类型对照（决定模板参数类型：Integer→`Number`、String→`String`、List/对象→`Json`，依据[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-lindorm-instance)）：Integer——`InstanceStorage`、`LindormNum`、`TsdbNum`、`SolrNum`、`StreamNum`、`FilestoreNum`、`Period`、`ColdStorage`；String——`InstanceName`、`VpcId`、`VSwitchId`、`ZoneId`、`DiskCategory`、`InstanceChargeType`、`PeriodUnit`、`ResourceGroupId`、`CoreSpec` 与引擎规格 `LindormSpec`/`TsdbSpec`/`SolrSpec`/`FilestoreSpec`/`StreamSpec`；List——`SecurityIpList`。
- 计费方式 `InstanceChargeType` 取 `PREPAY`（包年包月）或 `POSTPAY`（按量付费，默认）：选 `PREPAY` 必须同时传购买时长 `Period`，且文件引擎节点数 `FilestoreNum` 的合法上限随计费方式变化，切换计费方式不能只改 `InstanceChargeType`——条件取值与失败排查见[计费与配置排查专题](knowledge://clouds/aliyun/products/lindorm/lindorm-billing-troubleshooting.md)。
- 存储类型 `DiskCategory`：云存储取 `cloud_efficiency`（标准型）、`cloud_ssd`（性能型）、`capacity_cloud_storage`（容量型）；本地盘取 `local_ssd_pro` / `local_hdd_pro`，此时节点规格由 `CoreSpec` 指定，条件必填细节与完整规格约束以[官方文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-lindorm-instance)为准。
- 引擎按需开通，节点数与节点规格成对配置：宽表 `LindormNum`/`LindormSpec`、时序 `TsdbNum`/`TsdbSpec`、搜索 `SolrNum`/`SolrSpec`、文件 `FilestoreNum`/`FilestoreSpec`、流 `StreamNum`/`StreamSpec`。schema 节点数范围：宽表 0~400（单可用区 0~90，多可用区分档以官方文档为准）、时序 0~32、搜索 0~60、流 0~90；部分引擎节点数还随计费方式分档（文件引擎分档见排查专题），取值前核对官方文档。规格常见示例：`lindorm.g.xlarge`（每节点 4 独享 CPU 核、16 GB 内存）、文件引擎 `lindorm.c.xlarge`；摘录不全，勿把示例取值当完整白名单。
- 冷存储 `ColdStorage` 不填默认不开通，指定时为 800~1000000 GB。
- 访问与保护：`SecurityIpList` 设置 IP 白名单，`127.0.0.1` 表示禁止所有地址访问，支持网段写法（如 `192.168.0.0/24`），多个白名单用半角逗号分隔；`DeletionProtection` 释放保护默认 `false`；`ResourceGroupId` 指定实例所属资源组。
- 实例输出仅 `AuthInfos`、`InstanceId`、`JdbcUrlList`；`InstanceIds`、`Instances` 是查询资源的输出，不能在实例资源上引用。`AuthInfos`、`JdbcUrlList` 的内部结构以官方文档为准。

## 查询已有实例：DATASOURCE::Lindorm::Instances

- 复用已有实例时用数据源查询，不要用 `ALIYUN::Lindorm::Instance` 重复创建；数据源是只读查询，不能承担新建或配置实例的职责。
- 按 ID 精确过滤用输入属性 `InstanceIds`（列表，最多 20 项）；按名称模糊搜索用 `QueryStr`（字符串关键字，不是按 ID 查询）。还可按 `ServiceType`、`SupportEngine`（1=搜索、2=时序、4=宽表，完整取值与组合见官方文档）、`ResourceGroupId`、`Tags`（最多 5 项）过滤；`RefreshOptions` 控制栈更新时是否刷新查询结果（`Always`/`Never`）。
- 易错点：输入属性 `InstanceIds`（位于 `Properties`，过滤条件）与输出属性 `InstanceIds`（经 `Fn::GetAtt` 获取的查询结果）同名但层级不同；输出 `Instances` 的嵌套字段以[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/alibaba-cloud-data-source-resource-lindorm-instances)为准，不得凭字段名推断。
- 依赖：查询同一模板内新建的实例时，把实例 `InstanceId` 经 `Fn::GetAtt` 传入数据源 `InstanceIds` 即建立隐式依赖（也可用 `DependsOn` 显式声明），确保查询在创建完成后执行；查询栈外已有实例不需要该依赖。最短局部片段（占位符替换为用户指定的逻辑 ID）：

```json
"<数据源逻辑ID>": {
  "Type": "DATASOURCE::Lindorm::Instances",
  "Properties": {
    "InstanceIds": [{ "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] }]
  }
}
```

取值核对顺序：本页与专题已核对的取值（必填属性、属性类型对照、计费条件联动、输出列表等）可直接写入模板，无需再联网抓取官方文档复核；仅当模板实际需要的取值或约束未覆盖、被截断或存疑时，才查对应官方 ROS 资源文档或 `GetResourceType`，不推断缺失细节。若外网抓取失败（如域名解析失败），不要反复重试抓取：已核对的取值照常使用，仍未覆盖的字段按存疑处理并说明不确定性，不臆造取值。
