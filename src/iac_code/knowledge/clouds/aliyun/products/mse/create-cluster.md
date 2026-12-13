# 规划与创建 MSE 集群

需要通过 ROS 新建 Nacos、ZooKeeper 等注册配置中心集群时，使用 `ALIYUN::MSE::Cluster`；只发现既有集群时改用[查询与复用 MSE 集群](knowledge://clouds/aliyun/products/mse/query-clusters.md)，不要为读取同栈集群自身输出额外创建数据源。本资源的完整属性与输出见[`ALIYUN::MSE::Cluster` 官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mse-cluster#concept-2517296)。

## 引擎、版本、规格与容量

按官方资源页及目标环境的 `ROS/GetResourceType` 核对以下会改变部署结果的条件：

1. **先匹配引擎与引擎版本。** `ClusterType`、`ClusterVersion` 均为必填。常见引擎示例包括 `ZooKeeper`、`Nacos-Ans`，专业版版本示例包括 `NACOS_2_0_0`、`ZooKeeper_3_8_0`。这些不是完整枚举；产品层面支持 Eureka，也不能据此推断当前 ROS 资源接受同名取值。
2. **显式确认版本系列。** `MseVersion` 虽在 schema 中为可选，官方说明除特殊情况外必须填写。常见示例为 `mse_pro`（专业版）和 `mse_dev`（开发版）；其他形态的准确取值和地域支持应查询当前定义。
3. **规格不能脱离引擎和地域选择。** `ClusterSpecification` 为必填。专业版常见示例有 `MSE_SC_1_2_60_c`、`MSE_SC_2_4_60_c`、`MSE_SC_4_8_60_c`；示例清单不完整，实际可选规格以当前资源定义和地域支持为准。
4. **节点数同时受通用范围和版本系列约束。** `InstanceCount` 是必填整数，官方资源页给出通用范围 1～9；参数化时使用 ROS `Number` 参数。若当前资料未完整列出分版本约束，应继续查询目标 schema 和产品文档，不根据旧稿或截断示例补齐。
5. **计费方式不能替代版本系列。** `ChargeType` 的常见写法为 `PREPAY`（包年包月）和 `POSTPAY`（按量付费），完整 `AllowedValues` 以 schema 为准，不自行转换大小写。Serverless 版忽略该属性。

`NetType` 也是必填属性。修改版本系列时，应重新检查引擎版本、规格、节点数、计费和网络组合；静态结构正确不代表该组合在目标地域有库存或可部署。

## 网络与资源依赖

`NetType` 的完整取值为 `privatenet`（私网）和 `pubnet`（公网）。`ConnectionType` 表示接入方式，包括 `slb` 和 `single_eni`，二者不是同一层配置。以下条件来自[集群网络相关资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mse-cluster#concept-2517296)：

- **`ConnectionType=slb`：**此时 `PubNetworkFlow` 才有效，范围为 0～5000 Mbps。`0` 表示不创建公网 SLB，`1` 及以上表示固定带宽值；不要把该字段用于 `single_eni`。
- **`ConnectionType=single_eni`：**此时 `EipEnabled` 控制是否通过弹性公网 IP 开启公网访问，`SecurityGroupType` 指定实例安全组类型；不要与 `PubNetworkFlow` 跨模式混填。
- **地域和版本限制：**部分地域的开发版仅支持 `single_eni`。因此，`NetType=pubnet` 不是跳过接入方式核对的理由，模板可写也不等于组合可部署。

`VpcId`、`VSwitchId` 在 schema 中为可选，但具体部署模式可能另有条件必填要求：

- **复用既有网络：**传入已核实的 VPC、交换机 ID，不在模板中重复创建由其他栈或平台管理的网络。
- **同栈创建网络：**通过 `Ref` 引用对应网络资源，将返回的 ID 传给集群并形成创建顺序；引用前确认该资源的 `Ref` 返回值符合目标 ID 类型。
- **条件不明确时：**核对所选模式的官方资源定义，不凭 OpenAPI 或 SDK 参数推断 ROS 的条件必填关系。

## 扩展配置与创建结果

- 需要白名单条目时使用 `AclEntryList`，具体条目格式和限制以资源定义为准。`AclId` 是创建后的输出，不是同一用途的输入字段。
- `ClusterAliasName` 是可选别名，可用于后续按别名查询，但不替代集群唯一 ID。计划由数据源查询时，应同时考虑模糊匹配和结果数量，详见[查询专题](knowledge://clouds/aliyun/products/mse/query-clusters.md)。
- `RequestPars` 是 JSON 格式的扩展请求参数，名称按官方拼写保留。不能用未核实的扩展内容绕过已知的 ROS 条件约束。
- 创建标签使用 `Tags`，最多 20 项，每项的 `Key` 必填；`Value` 及标签键值的其他限制按当前 schema 核对。需要指定资源组时使用 `ResourceGroupId`。
- 只需集群标识或 ACL 时，可直接通过 `Fn::GetAtt` 读取 `ClusterId`、`AclId`。`IntranetAddress`、`InternetAddress` 等接入输出按实际网络配置使用；公网地址、域名或端口是否存在取决于公网能力是否启用。
- `HealthStatus` 等状态输出必须来自官方输出列表。写出包含该输出的表达式不等于部署成功或健康检查已经通过。

完整条件属性、标签限制和输出列表以[资源 schema 与官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mse-cluster#concept-2517296)为准。创建失败或公网输出不符合预期时，先检查选型组合、地域支持、网络依赖和条件属性搭配。
