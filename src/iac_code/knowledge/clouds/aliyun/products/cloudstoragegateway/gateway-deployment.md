# 网关部署选型与配置（ALIYUN::CloudStorageGateway::Gateway）

返回产品入口：[云存储网关](knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md)。本页按部署决策组织 `ALIYUN::CloudStorageGateway::Gateway` 的配置判断；字段完整定义见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)。

## 何时采用

需要一个以 OSS 为后端、对外提供 NFS/SMB 或 iSCSI 访问的网关实例时，声明本资源创建网关；创建成功后经 `{"Fn::GetAtt": ["<网关逻辑ID>", "GatewayId"]}` 取网关 ID。加入已有集群还是按地域新建归属，见[复用已有网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)。

## 决策一：部署在云上还是本地（Location、Category）

- `Location` 必填，取值 `Cloud` 或 `On_Premise`（逐字一致，注意下划线）。云上网关随 VPC 网络部署；本地网关运行在用户数据中心。
- `Category` 必填，官方描述默认值 `Cloud`；摘要未枚举完整允许取值，其他取值须查官方 schema。必填属性显式写入，不因存在默认值而省略；该「默认值」是服务侧语义，不构成给模板参数写 `Default` 的理由，参数是否带默认值以调用方的输入契约为准。
- 本地网关可忽略 `GatewayClass`、`VSwitchId`；`PublicNetworkBandwidth` 仅云网关支持。部署位置一旦选定，后续规格与网络字段按此适用性取舍。

## 决策二：提供文件还是块服务（Type）

- `Type` 必填，取值 `File`（NFS/SMB 文件网关）或 `Iscsi`（iSCSI 块网关），大小写逐字一致。按应用现有访问协议选择：文件共享用 `File`，磁盘/块设备用 `Iscsi`（服务能力见[什么是云存储网关](https://help.aliyun.com/zh/csg/product-overview/what-is-csg)）。

## 决策三：按负载条件选规格与性能排查（GatewayClass）

适用于云上文件网关（`Location=Cloud`、`Type=File`）的规格选择与性能问题回溯；本地网关忽略该字段（适用性见决策一）。`GatewayClass` 为可选属性，官方资源文档标注**不允许更新**：规格档位在创建网关时选定，建栈前就要按负载选对，建栈后不能靠更新该属性原地调整规格；更换档位需另行规划，具体方式以官方操作文档核实为准（[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)）。

官方《什么是云存储网关》按负载条件给出文件网关档位推荐（[来源](https://help.aliyun.com/zh/csg/product-overview/what-is-csg)）：

| 负载条件 | 推荐文件网关档位 |
| --- | --- |
| 小文件的备份和共享读写场景 | 标准型或基础型 |
| 对性能有一定要求，或同时有多个客户端访问数据 | 增强型/性能型 |

- 表中是产品规格档位名称，不是 `GatewayClass` 的取值枚举：官方摘要未枚举该属性允许值，实际填写的字符串须以[官方产品规格](https://help.aliyun.com/zh/csg/product-overview/specifications)与[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)核实后填写，不得把档位中文名或猜测值当枚举写入，也不据档位名称做吞吐/时延承诺。
- **性能排查顺序**（多客户端并发访问慢、备份吞吐不足时）：
  1. 先核对创建时所选规格：确认栈模板中 `GatewayClass` 实际取值（或控制台显示的网关规格）对应的档位，对照上表判断与负载类型是否匹配；
  2. 再核对客户端并发量与吞吐需求是否超出该档位的能力上限：查[产品规格](https://help.aliyun.com/zh/csg/product-overview/specifications)中的「云上文件网关规格说明表」，逐档位对照最大可挂载客户端数、最大 OSS 同步带宽、网关最大读/写带宽与缓存容量区间，并核对文件数、文件共享数量上限等容量指标；档位间的差异主要体现在带宽、缓存与文件数/共享数量上限等指标，勿仅凭最大可挂载客户端数判断档位是否够用（该页另列线下文件网关规格表，勿混用）；
  3. 排除规格错配后，再查网络接入（`PublicNetworkBandwidth` 配置与上云链路质量）与本地缓存（文件网关以本地存储空间作热数据缓存，核对缓存容量是否够用）。把小规格档位承接多客户端并发负载导致的慢直接当网络故障排查，是常见误判。

## 决策四：计费与公网带宽（PostPaid、ReleaseAfterExpiration、PublicNetworkBandwidth）

- `PostPaid` 可选布尔：`true` 按量付费，`false` 包年包月；默认 `false`。属可选项，未要求时不主动补写默认值。
- `ReleaseAfterExpiration` 可选布尔：包年包月到期是否自动释放网关，`true` 表示自动释放；`false` 的完整语义官方摘要截断，启用前查[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)。
- `PublicNetworkBandwidth` 可选整数，范围 5–200，仅云网关支持，本地网关忽略；其余配置说明摘要截断，启用前查官方 schema。

## 决策五：云上网络接入（VSwitchId、SecondaryVSwitchId）

- 云网关经交换机接入网络。官方对 `VSwitchId` 有「vSwitch 必须位于同一…」的网络位置约束，摘要在此截断；启用前按官方 schema 确认完整网络/地域要求，不要凭猜测填交换机。
- `SecondaryVSwitchId` 可选，指定备用交换机。
- 非可信环境部署另有 `UntrustedEnvId`、`UntrustedEnvInstanceType` 两个可选字段；实例规格枚举摘要未提供，需要时查官方 schema。

## 命名与描述（Name、Description）

- `Name` 必填：须以字母或中文字符开头，官方摘要含 60 字符的长度约束但文本截断（最小长度与完整字符集未给出），完整命名规则以[官方文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)为准。
- `Description` 可选，长度 0–255，是网关 `Properties` 下的资源属性。注意区分三层描述：资源属性 `Description`、ROS 模板顶层 `Description`、参数定义内的 `Description`；后两者不是本资源的属性，不在资源 schema 的属性清单内。调用方明确限定模板字段范围时，三层描述均不主动补写；复核按调用方给出的字段范围双向核对键集——既没有少写必填项，也没有多写未要求的可选键（无论资源属性还是参数定义内的键，例如给已无 `Default` 的参数补写 `Required: true` 来「强调必填」——参数必填与否以调用方的输入契约为准，未要求该键就不补写），多写字段时 JSON 解析与类型检查照样通过。

## 最短局部片段（常见示例，占位符）

云上文件网关的 `Properties` 节选，仅示意字段组合；`Category` 取 `Cloud` 是文档默认值的常见示例，完整取值以官方 schema 为准；`GatewayClass` 按决策三的负载对照选档位，摘要未枚举取值，实际取值须查官方产品规格与资源 schema 后填写：

```json
"Properties": {
  "Category": "Cloud",
  "Location": "Cloud",
  "Type": "File",
  "Name": "<网关名称>",
  "GatewayClass": "<规格，查官方 schema>",
  "VSwitchId": "<交换机ID>",
  "StorageBundleId": "<集群ID或引用表达式>"
}
```

## 易错边界

- **类型短名不是逻辑 ID**：`ALIYUN::CloudStorageGateway::Gateway` 末段 `Gateway` 只是资源类型名的一部分；资源的逻辑 ID 以调用方契约明确给出的业务名称为准，两者常常不同。`Resources` 下的资源键、`Fn::GetAtt` 的第一个元素、以及调用方要求按逻辑 ID 派生参数名时的参数名前缀，三处必须用同一个调用方指定的逻辑 ID；不要因为返回属性叫 `GatewayId` 就把类型短名 `Gateway` 当逻辑 ID，也不要丢掉前缀直接用属性原名命名参数。这几处内部一致时 JSON 解析与模板校验照样通过，但资源名、参数名与输出引用会整体偏离调用方契约；复核时逐项核对资源声明、各属性 `Ref` 绑定与下游引用是否都对应同一个调用方命名的资源，对照调用方给出的名称，而不是对照资源类型名。
- **`GatewayId` 只由创建资源返回**：`DATASOURCE::CloudStorageGateway::StorageBundle` 的输出清单（见[复用已有网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)）中没有 `GatewayId`；输出网关 ID 时 `Fn::GetAtt` 的资源操作数必须是本栈中 `ALIYUN::CloudStorageGateway::Gateway` 资源实际的逻辑 ID，不能借用数据源或其他资源的输出。
- 把 `Location` 写成 `On-Premise`、`Type` 写成 `file`/`ISCSI` 等变体会校验失败，枚举必须逐字。
- 本地网关照抄云网关的规格/交换机/公网带宽字段属于无效配置方向；先定 `Location` 再取舍字段。
- 属性均为 `Properties` 下顶层字段，无嵌套对象；ROS 属性约束以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)为准，底层 CreateGateway API 的参数名、必填性与层级是服务端接口定义，不能照搬为 ROS 属性写法。
- 逐属性核对 `Ref` 绑定的语义：`Category` 这类业务属性只接受网关类别取值（文档默认 `Cloud`），应绑定专门的类别参数或字面值，被引用参数的类型与取值限制须与属性定义一致（如 `Category` 为 String 属性，对应参数应声明 `Type: String`，类型按资源 schema 补齐，不凭猜测）；把控制资源启停的开关参数误绑到业务属性，JSON 解析与类型检查都发现不了，部署时会把开关值当网关类别传入导致失败。启停逻辑应作用于资源的 `Condition`，不是塞进业务属性。
- 条件创建的语义核对：网关仅在特定开关取值下创建时，逐项核对资源 `Condition` 引用的是「应创建时为真」的条件；同时定义了启用与暂停两个互反条件时，选到反义条件模板照样通过解析与校验，但资源创建时机与业务意图相反。引用该网关 `GatewayId` 的输出应置于与资源相同的启用条件下，避免条件不成立时引用未被创建的网关。
