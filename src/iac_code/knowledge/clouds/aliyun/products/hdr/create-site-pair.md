# 创建与核对 HDR 站点配对

本页覆盖 `ALIYUN::HDR::SitePair` 的创建期资源配置与依赖，用于建立主备站点配对并在创建后取得站点配对与两侧站点 ID；其他 HDR 资源类型不在本页范围。产品入口见 [混合云容灾 HDR](knowledge://clouds/aliyun/products/hdr/hdr.md)，建成后的变更与失败排查见 [排查与变更 HDR 站点配对](knowledge://clouds/aliyun/products/hdr/troubleshoot-site-pair.md)。只用备份、演练、故障切换等服务端能力而不涉及 ROS 站点配对时，查 [混合云容灾服务文档](https://help.aliyun.com/zh/hdr/)。

## 必需输入与依赖

8 个必填字段直接位于资源 `Properties` 下，由调用方成对提供，不要用占位值或猜测值补齐缺失输入：

- 主站点：`PrimarySiteName`、`PrimarySiteRegionId`、`PrimarySiteType`、`PrimarySiteVpcId`
- 备站点：`SecondarySiteName`、`SecondarySiteRegionId`、`SecondarySiteType`、`SecondarySiteVpcId`

含可选的 `SitePairType`、`PrimarySiteZoneId`、`SecondarySiteZoneId` 在内，全部 11 个属性均为 String，没有 Number 或 Json 属性；模板参数一律按 `String` 声明，不要按名称或「类型」字样猜成整数或对象（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)）。

### 复用已有 VPC 还是同栈创建

- 复用已有 VPC：两侧 VPC 已存在时，把 VPC ID 作为模板参数由调用方提供，资源属性引用该参数；VPC 须真实存在且可用，不要在模板中猜测或生成已有 VPC 的 ID。
- 同栈创建 VPC：需要随模板准备网络时，在同一模板中另行声明 VPC 资源，并在 `PrimarySiteVpcId` / `SecondarySiteVpcId` 中用 `Ref` 引用其逻辑 ID；该资源自身没有创建 VPC 的字段。
- `Ref` 已建立隐式依赖，通常无需重复声明 `DependsOn`；仅当部署顺序无法用引用关系表达时才补充。

最短局部片段（仅示意两侧 VPC 属性的引用写法，名称均为占位符，不是完整模板）：

```json
"Properties": {
  "PrimarySiteVpcId": { "Ref": "<主站点VPC参数或同栈VPC资源>" },
  "SecondarySiteVpcId": { "Ref": "<备站点VPC参数或同栈VPC资源>" }
}
```

## 模板参数与绑定

为外部输入声明模板参数时，逐参数按调用方的明确要求复核：

- 逻辑 ID：`Resources` 下的资源键名用调用方在需求中指代该资源的名称，类型名只出现在 `Type` 字段。业务名、交付环节名等间接指代同样算指定——需求说「某名称对应某产品的某资源类型」时，该名称就是指定的逻辑 ID，不要因为它不像资源名、或没有单独给出逻辑 ID 字段就当作未指定；调用方给出的输出名通常由同一名称派生，可交叉核对词根。资源类型短名（如 `SitePair`）绝不是默认逻辑 ID；仅当需求未以任何名称指代资源时才自拟。取错的连带影响与修正顺序见[排查专题](knowledge://clouds/aliyun/products/hdr/troubleshoot-site-pair.md)。
- 命名：调用方明确指定的参数名照用；未单独指定的按调用方给出的命名约定派生，常见约定是「资源逻辑 ID 拼接属性原名」，逻辑 ID 用资源键名而非类型名。属性键始终用 ROS 原名，不改写、不翻译。
- 类型与必填：参数类型按上文资源定义声明；必填输入不设 `Default`，无默认值的参数即为必填输入。必填性只由「无 `Default`」表达，ROS 模板参数不用 `Required` 字段标记必填，不要为表达「必填」而额外添加 `Required: true`。
- 字段最小化：参数定义只保留调用方明确要求的字段，资源级 `Metadata` 与参数内未被要求的 `Description`、`AllowedValues`、`NoEcho`、`AssociationProperty`、`Required` 等都不自行添加，仅当调用方明确要求时才写入（如指定取值限制用 `AllowedValues`）。该资源通常无需补充任何参数字段；仅多出未要求的 `Description` 或 `Required` 也会改变交付的参数集合，可能导致输入参数类复核失败，交付前逐参数对照调用方要求复核。
- 绑定与引用：每个属性 `Ref` 为它自己准备的参数，不挪用其他资源的输入；下游 `Outputs` 用 `Fn::GetAtt` 读取资源实际返回属性，不用输入参数替代资源返回值。

## 条件与输出

- 可选的 `SitePairType`、`PrimarySiteZoneId`、`SecondarySiteZoneId` 按配对拓扑成组取舍：先判定跨可用区与否，再定配对类型取值与可用区字段填/省略，不为「完整性」补可选默认值；场景核对、澄清规则与误填后果见[配对拓扑选型](knowledge://clouds/aliyun/products/hdr/choose-site-pair-topology.md)。
- 创建成功后可用 `Fn::GetAtt` 获取 `SitePairId`（站点配对 ID）、`PrimarySiteId`（主站点 ID）或 `SecondarySiteId`（备站点 ID），例如 `{"Fn::GetAtt": ["<资源逻辑ID>", "SitePairId"]}`；这些 ID 只在资源创建成功后可取。
- 输出名与引用目标分别核对：输出名符合调用方要求，不代表 `Fn::GetAtt` 的第一个操作数正确；它必须指向调用方指定的那个已声明资源，第二个操作数才是该资源支持的返回属性。其他资源引用这些 ID 时同样引用声明该 SitePair 的资源，不要引用参数或未声明资源。

## 易错边界

- 只给一侧站点补齐字段会导致站点配对不完整；主/备两侧的必需字段都要核对。
- 把 VPC ID 写成网段、交换机 ID 或地域 ID，会导致依赖错误。
- `PrimarySiteType` / `SecondarySiteType` 是站点自身类型，`SitePairType` 是配对类型；三者不能互相替代。
- 把控制资源是否创建的开关参数误用作站点名称等业务值，或挪用另一个资源的输入，会让输入语义错位，创建出的配对与预期不符。
- 字段层级以官方 ROS schema 为准，不要按 API/SDK 参数名推断 ROS 属性层级；官方文档与本页不一致时，以目标版本官方 schema 为准。
- 模板结构与引用校验通过不代表云端库存、权限、部署结果或运行时健康已验证。

## 来源

- [`ALIYUN::HDR::SitePair` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)
- [混合云容灾服务](https://help.aliyun.com/zh/hdr/)
