# 阿里云服务网格 ASM

阿里云服务网格 ASM（Service Mesh）是全托管、兼容社区 Istio 的服务网格平台：控制面由 ASM 托管，数据面代理部署在业务集群中，提供服务间流量路由与拆分、双向 TLS 与基于身份的认证授权、限流与访问控制，以及网格可观测性（指标、日志、链路追踪），减轻自建 Istio 的开发运维负担。数据面支持 ACK 托管集群、容器计算服务 ACS、ACK Serverless、ACK Edge、ACK One 注册集群等形态，并有 Sidecar（每 Pod 注入 Envoy）与 Ambient（节点四层代理、按需七层代理）两种模式。注意：自 2025 年 02 月 17 日起，ACK Serverless 集群对尚未创建过集群的新用户关闭新建集群入口，选择数据面形态前先确认账号是否受影响。产品定位、架构与模式取舍见[什么是服务网格 ASM](https://help.aliyun.com/zh/asm/product-overview/what-is-asm)。

在 ROS 中用 `ALIYUN::ASM::ServiceMesh` 创建服务网格实例（托管控制面），资源定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-asm-servicemesh)。

## 核心选型：实例规格与版本

规格由纳入网格管理的业务 Pod 数量与是否生产环境决定。`ClusterSpec` 取值 `standard`/`enterprise`/`ultimate`，对应标准版/企业版/旗舰版：标准版仅供功能测试体验（50 以内 Pod，不推荐生产）；企业版面向中小规模生产（1000 以内 Pod，有 SLA 保障）；旗舰版面向大规模生产（10000 以内 Pod）。按 Pod 规模与是否生产选档的完整对照、`Edition` 与 `IstioVersion` 取值的确认方式见[实例规格与版本的选型条件](knowledge://clouds/aliyun/products/asm/asm-edition-selection.md)。

## 资源依赖与创建条件

- 必填 `VpcId`（string）与 `VSwitches`（list）：实例落在已有 VPC 内；`VSwitches` 为 vSwitch ID 的 JSON 数组（如 `["vsw-****"]`），所传 vSwitch 必须属于该 VPC，不要用单个 ID 字符串替代数组。
- 复用已有网络：ID 经参数传入，`VpcId` 用 String 参数、`VSwitches` 用能承载列表结构的 Json 参数整体 `Ref`；同栈创建：在模板中声明 VPC/vSwitch 资源并 `Ref` 其逻辑 ID，引用即建立创建顺序依赖，引用目标必须在模板内可解析。参数可声明 `AssociationProperty` 辅助控制台选择已有资源，属可选增强，具体取值以官方 ROS 文档为准。
- `GuestCluster`（string，可选）：创建实例时可顺带添加数据面集群；不指定则不添加，添加集群不是创建实例的前置条件。
- 部分能力有服务开通前置（日志服务 SLS、链路追踪、Prometheus 监控），写开关字段不能替代开通，详见[能力配置与易错边界](knowledge://clouds/aliyun/products/asm/asm-capabilities.md)。

## 输出与条件引用

- 官方文档列出的返回属性为 `ServiceMeshId`（实例 ID），用 `{"Fn::GetAtt": ["<资源逻辑ID>", "ServiceMeshId"]}` 读取；它是返回值，不能写入 `Properties`。需要其他返回属性时先查官方 schema 确认。
- `Ref` 可指向已声明资源、已声明参数或支持的伪参数；`Fn::GetAtt` 只能取已声明资源的合法属性。两者合法目标集合不同，不得混用。
- 资源带 `Condition` 时，引用它的输出应带同一条件，避免条件为假时引用未创建的资源；条件在 `Conditions` 中用 `Fn::Equals` 等函数定义，资源级 `Condition` 与 `Type`、`Properties` 同级，输出级 `Condition` 与 `Value` 同级。

最短局部片段（逻辑 ID 与参数名均为占位符）：

```json
"Properties": {
  "VpcId": {"Ref": "<VpcId参数或资源逻辑ID>"},
  "VSwitches": {"Ref": "<VSwitches的Json参数或资源逻辑ID>"}
}
```

输出值写作 `{"Fn::GetAtt": ["<资源逻辑ID>", "ServiceMeshId"]}`。

## 按需读取与资料查找顺序

- 只创建实例并输出实例 ID 时，上面的「资源依赖与创建条件」「输出与条件引用」已覆盖必填网络字段与 `ServiceMeshId` 输出，不必展开专题。
- 按 Pod 规模与是否生产选档，或确认 `ClusterSpec`/`Edition`/`IstioVersion` 取值：读[实例规格与版本的选型条件](knowledge://clouds/aliyun/products/asm/asm-edition-selection.md)。
- CLB 计费与公网暴露、访问日志、可观测与审计、流量治理、功能开关、自定义 CA 等会改变设计与排查结论的条件：读[能力配置与易错边界](knowledge://clouds/aliyun/products/asm/asm-capabilities.md)。
- 字段级细节（完整枚举、嵌套子字段、默认值）以 ROS `GetResourceType` 的 `ALIYUN::ASM::ServiceMesh` schema 为准，[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-asm-servicemesh)作对照；未确认的取值标为未确认项，不臆造。
- 文档检索或元数据接口报域名解析失败、临时不可用等错误，只说明本次查询没取到资料，不代表字段不存在或不受支持；不要反复重试同一查询，改用本页已给出的官方链接与已确认字段继续设计。
