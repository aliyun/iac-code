# 创建与核对 HDR 站点配对

本专题覆盖 `ALIYUN::HDR::SitePair` 的创建期资源配置与依赖；其他 HDR 资源类型和服务端操作不在本页范围。产品入口见 [混合云容灾 HDR](knowledge://clouds/aliyun/products/hdr/hdr.md)，已创建后的变更与失败排查见 [排查与变更 HDR 站点配对](knowledge://clouds/aliyun/products/hdr/troubleshoot-site-pair.md)。

## 何时采用

- 模板需要建立 HDR 主站点与备站点的配对关系，并在创建后取得站点配对与两侧站点 ID。
- 两侧站点的名称、地域、类型、所属 VPC 由调用方成对提供；不要用占位值或猜测值补齐缺失输入。
- 只使用备份、演练、故障切换等服务端能力而不涉及 ROS 站点配对时，本页不适用，查 [混合云容灾服务文档](https://help.aliyun.com/zh/hdr/)。

## 必需输入与依赖

`ALIYUN::HDR::SitePair` 的 8 个必填字段均为 string，直接位于资源 `Properties` 下：

- 主站点：`PrimarySiteName`、`PrimarySiteRegionId`、`PrimarySiteType`、`PrimarySiteVpcId`
- 备站点：`SecondarySiteName`、`SecondarySiteRegionId`、`SecondarySiteType`、`SecondarySiteVpcId`

该资源全部属性（含可选的 `SitePairType`、`PrimarySiteZoneId`、`SecondarySiteZoneId`）在官方属性表中均为 String，没有 Number 或 Json 类型的属性；为它的输入声明模板参数时一律按 `String` 处理，不要按名称或「类型」字样猜成整数或对象。字段含义、必填性与输出属性见 [`ALIYUN::HDR::SitePair` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)。

### 复用已有 VPC 还是同栈创建

- 复用已有 VPC：两侧 VPC 已存在时，把 VPC ID 作为模板参数由调用方提供，资源属性引用该参数。VPC 须真实存在且可用，不要在模板中猜测或生成已有 VPC 的 ID。
- 同栈创建 VPC：需要随模板准备网络时，在同一模板中另行声明 VPC 资源，并在 `PrimarySiteVpcId` / `SecondarySiteVpcId` 中用 `Ref` 引用其逻辑 ID。`ALIYUN::HDR::SitePair` 自身没有创建 VPC 的字段。
- `Ref` 已建立隐式依赖，通常无需重复声明 `DependsOn`；仅当部署顺序无法用引用关系表达时才补充 `DependsOn`。

最短局部片段（仅示意两侧 VPC 属性的引用写法，名称均为占位符，不是完整模板）：

```json
"Properties": {
  "PrimarySiteVpcId": { "Ref": "<主站点VPC参数或同栈VPC资源>" },
  "SecondarySiteVpcId": { "Ref": "<备站点VPC参数或同栈VPC资源>" }
}
```

## 模板参数与绑定

为外部输入声明模板参数时，逐参数按调用方的明确要求复核：

- 逻辑 ID：`Resources` 下的资源键名用调用方明确指定的名称，不要用资源类型短名（如 `SitePair`）或自拟名替代；类型名只出现在 `Type` 字段。
- 命名：调用方明确指定的参数名照用；未单独指定的按调用方给出的命名约定派生，常见约定是「资源逻辑 ID 拼接属性原名」，其中的逻辑 ID 指上一步确定的资源键名，不是 `ALIYUN::HDR::SitePair` 的类型名。逻辑 ID 取错会连带全部派生参数名、`Ref` 目标与 `Fn::GetAtt` 的资源操作数一起错位。属性键始终用 ROS 原名，不改写、不翻译。
- 类型与必填：参数类型遵循资源定义（该资源全部属性为 String，见上节）；必填输入不设 `Default`，ROS 中无默认值的参数即为必填输入。
- 字段最小化：参数定义只保留调用方明确要求的字段。「不另加元数据」不只指资源级 `Metadata`，也包括参数定义内未被要求的字段——不要自行添加 `Description`、`AllowedValues`、`NoEcho`、`AssociationProperty` 等；仅当调用方明确要求时才写入（如指定取值限制用 `AllowedValues`、Json 参数开启 `NoEcho`）。该资源没有 Number/Json 属性，通常没有任何需要补充的参数字段。多余的元数据字段会改变交付的参数集合；即使每个参数的类型、命名与绑定都正确，仅多出未要求的 `Description` 也可能导致输入参数类复核失败，交付前逐参数对照调用方要求复核。
- 绑定与引用：每个属性 `Ref` 为它自己准备的参数，不挪用其他资源的输入；下游 `Outputs` 用 `Fn::GetAtt` 读取资源实际返回属性，不用输入参数替代资源返回值。

## 条件与输出

- `SitePairType` 是配对类型，官方属性表列出取值 `cloud2cloud`、`zone2zone`（语义与完整定义以官方资源定义为准）。先确认配对类型表示跨可用区容灾，再写入可选的 `PrimarySiteZoneId` / `SecondarySiteZoneId`；非该场景不写这两个字段，也不为“完整性”补可选默认值。
- `PrimarySiteRegionId` / `SecondarySiteRegionId` 是两侧地域 ID；可用区字段只在满足跨可用区条件时生效，不能用地域字段替代。
- 创建完成后，可用 `Fn::GetAtt` 获取 `SitePairId`（站点配对 ID）、`PrimarySiteId`（主站点 ID）或 `SecondarySiteId`（备站点 ID），例如 `{"Fn::GetAtt": ["<资源逻辑ID>", "SitePairId"]}`。
- 这些 ID 只在资源创建成功后可取；其他资源引用它们时应引用声明该 SitePair 的资源，不要引用参数或未声明资源。
- 输出名与引用目标分别核对：输出名符合调用方要求，不代表 `Fn::GetAtt` 的第一个操作数正确；它必须指向调用方指定的那个资源逻辑 ID，第二个操作数才是该资源支持的返回属性。

## 易错边界

- 只给一侧站点补齐字段会导致站点配对不完整；主/备两侧的必需字段都要核对。
- 把 VPC ID 写成网段、交换机 ID 或地域 ID，会导致依赖错误。
- `PrimarySiteType` / `SecondarySiteType` 是站点自身类型，`SitePairType` 是配对类型；三者不能互相替代。
- 每个属性绑定它自己的输入：把控制资源是否创建的开关参数误用作站点名称等业务值，会让输入语义错位，创建出的配对与预期不符；也不要挪用另一个资源的输入。
- 字段层级以官方 ROS schema 为准，不要按 API/SDK 参数名推断 ROS 属性层级。
- 模板结构与引用校验通过不代表云端库存、权限、部署结果或运行时健康已验证。
- 本页只覆盖创建期核对：站点对建成后修改任一输入都不属于原地更新（官方属性表将全部属性标注为不允许更新），变更处置与创建/更新失败的分类排查见 [排查与变更 HDR 站点配对](knowledge://clouds/aliyun/products/hdr/troubleshoot-site-pair.md)。
- 官方文档与本页不一致时，以目标版本官方 schema 为准。

## 来源

- [`ALIYUN::HDR::SitePair` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)
- [混合云容灾服务](https://help.aliyun.com/zh/hdr/)
