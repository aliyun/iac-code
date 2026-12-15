# 创建与核对 HDR 站点配对

本专题覆盖 `ALIYUN::HDR::SitePair` 的资源配置、依赖与排查；其他 HDR 资源类型和服务端操作不在本页范围。

## 何时采用

- 模板需要建立 HDR 主站点与备站点的配对关系，并在创建后取得站点配对与两侧站点 ID。
- 两侧站点的名称、地域、类型、所属 VPC 由调用方成对提供；不要用占位值或猜测值补齐缺失输入。
- 只使用备份、演练、故障切换等服务端能力而不涉及 ROS 站点配对时，本页不适用，查 [混合云容灾服务文档](https://help.aliyun.com/zh/hdr/)。

## 必需输入与依赖

`ALIYUN::HDR::SitePair` 的 8 个必填字段均为 string，直接位于资源 `Properties` 下：

- 主站点：`PrimarySiteName`、`PrimarySiteRegionId`、`PrimarySiteType`、`PrimarySiteVpcId`
- 备站点：`SecondarySiteName`、`SecondarySiteRegionId`、`SecondarySiteType`、`SecondarySiteVpcId`

字段含义、必填性与输出属性见 [`ALIYUN::HDR::SitePair` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)。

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

## 条件与输出

- 先确认 `SitePairType` 表示跨可用区容灾，再写入可选的 `PrimarySiteZoneId` / `SecondarySiteZoneId`；非该场景不写这两个字段，也不为“完整性”补可选默认值。
- `PrimarySiteRegionId` / `SecondarySiteRegionId` 是两侧地域 ID；可用区字段只在满足跨可用区条件时生效，不能用地域字段替代。
- 创建完成后，可用 `Fn::GetAtt` 获取 `SitePairId`（站点配对 ID）、`PrimarySiteId`（主站点 ID）或 `SecondarySiteId`（备站点 ID），例如 `{"Fn::GetAtt": ["<资源逻辑ID>", "SitePairId"]}`。
- 这些 ID 只在资源创建成功后可取；其他资源引用它们时应引用声明该 SitePair 的资源，不要引用参数或未声明资源。

## 易错边界

- 只给一侧站点补齐字段会导致站点配对不完整；主/备两侧的必需字段都要核对。
- 把 VPC ID 写成网段、交换机 ID 或地域 ID，会导致依赖错误。
- `PrimarySiteType` / `SecondarySiteType` 是站点自身类型，`SitePairType` 是配对类型；三者不能互相替代。
- 字段层级以官方 ROS schema 为准，不要按 API/SDK 参数名推断 ROS 属性层级。
- 模板结构与引用校验通过不代表云端库存、权限、部署结果或运行时健康已验证。
- 官方文档与本页不一致时，以目标版本官方 schema 为准。

## 来源

- [`ALIYUN::HDR::SitePair` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)
- [混合云容灾服务](https://help.aliyun.com/zh/hdr/)
