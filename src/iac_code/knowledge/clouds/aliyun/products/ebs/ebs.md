# 块存储 EBS ROS 知识参考

本页地址：`knowledge://clouds/aliyun/products/ebs/ebs.md`。适用于阿里云 ROS 原生模板（JSON/YAML）中块存储 EBS 异步复制对的声明与查询，覆盖 `ALIYUN::EBS::DiskReplicaPair`（创建并管理复制对）与 `DATASOURCE::EBS::DiskReplicaPair`（查询已有复制对）；其他 EBS 资源类型不在本页范围内，使用前查官方资源目录。字段约束依据官方 GetResourceType 属性摘要与官方资源文档整理（见文末来源）；摘要截断或未覆盖的字段，使用时应查询目标官方 schema（ROS `GetResourceType` 或对应官方文档），无法确认时须显式说明，不得凭字段名或 API/SDK 参数推断 ROS 层级。通用 ROS 模板写法（条件部署、常用函数、Outputs Label 等）另见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。本页仅支撑模板生成与离线校验，不构成库存、权限、部署或运行时健康的验证结论。

范围补充：本页同时覆盖 `ALIYUN::EBS::DiskReplicaPairAddition`（将已有复制对加入复制对一致性组，建立成员关系），字段约束与完整示例见[复制对加入一致性组资源（DiskReplicaPairAddition）](#复制对加入一致性组资源diskreplicapairaddition)。本页覆盖以上三类类型；上段“其他 EBS 资源类型”指三类之外的类型，使用前查官方资源目录。该类型约束依据官方 GetResourceType 属性摘要与官方资源文档整理（见文末来源）。

## 导航

- [资源关系与最小使用场景](#资源关系与最小使用场景)
- [复制对资源的输入约束](#复制对资源的输入约束)
- [复制对加入一致性组资源（DiskReplicaPairAddition）](#复制对加入一致性组资源diskreplicapairaddition)
- [数据源的输入约束](#数据源的输入约束)
- [可引用输出属性](#可引用输出属性)
- [通用模板编写规则](#通用模板编写规则)
- [查询顺序与临时失败重试](#查询顺序与临时失败重试)
- [校验与适用边界](#校验与适用边界)
- [官方来源](#官方来源)

## 资源关系与最小使用场景

- `ALIYUN::EBS::DiskReplicaPair`：声明生产站点主盘到灾备站点备盘的异步复制对（容灾场景）。生产端由 `DiskId`（主盘 ID）与 `SourceZoneId`（生产站点可用区）描述；灾备端由 `DestinationDiskId`（备盘 ID）、`DestinationRegionId`（灾备地域）、`DestinationZoneId`（灾备可用区）描述。灾备地域独立指定，可表达跨地域容灾。该资源不创建云盘，盘 ID 为已有云盘 ID，由调用方经 `String` 参数提供，或 `Ref` 引用模板中已声明的盘资源；云盘资源本身的类型与约束不在本页来源范围内，需要时查询官方 schema。创建后以输出属性 `ReplicaPairId` 标识该复制对。
- `DATASOURCE::EBS::DiskReplicaPair`：只读数据源，按必填属性 `ReplicaPairId` 查询一个已存在的复制对，不创建云资源；`RefreshOptions` 控制栈更新时的刷新策略。
- 衔接方式：托管资源的输出 `ReplicaPairId` 可通过 `Fn::GetAtt` 作为数据源 `Properties.ReplicaPairId` 的取值，形成隐式依赖；仅查询已有复制对时，只需声明数据源，`ReplicaPairId` 写 `{"Ref": "<复制对ID参数>"}`。两类资源的可用输出属性一致（见[可引用输出属性](#可引用输出属性)），输出取值可经 `Fn::GetAtt` 取自任一已声明资源。
- `ALIYUN::EBS::DiskReplicaPairAddition`：把一个已存在的异步复制对加入一个已存在的复制对一致性组，建立成员关系；不创建云盘、复制对或一致性组。`ReplicaGroupId`（一致性组 ID）与 `ReplicaPairId`（复制对 ID）均为必填 string，指向已有资源，由调用方经 `String` 参数提供；复制对 ID 也可经 `Fn::GetAtt` 取自本模板已声明 `ALIYUN::EBS::DiskReplicaPair` 资源的 `ReplicaPairId` 输出，形成隐式依赖。一致性组须已存在；创建或管理一致性组的资源类型不在本页来源范围内，需要时查询官方资源目录与 schema。字段约束、输出与完整示例见[复制对加入一致性组资源（DiskReplicaPairAddition）](#复制对加入一致性组资源diskreplicapairaddition)。

最小局部示例（`<...>` 为占位符，须替换为用户指定的逻辑 ID 与参数名，不构成命名建议；参数需在 `Parameters` 中声明为 `String`、由调用方提供，此处从略；不是完整模板）：

```json
{
  "Resources": {
    "<复制对逻辑ID>": {
      "Type": "ALIYUN::EBS::DiskReplicaPair",
      "Properties": {
        "DiskId": {"Ref": "<主盘ID参数>"},
        "SourceZoneId": {"Ref": "<生产站点可用区参数>"},
        "DestinationDiskId": {"Ref": "<备盘ID参数>"},
        "DestinationRegionId": {"Ref": "<灾备站点地域参数>"},
        "DestinationZoneId": {"Ref": "<灾备站点可用区参数>"}
      }
    },
    "<查询逻辑ID>": {
      "Type": "DATASOURCE::EBS::DiskReplicaPair",
      "Properties": {
        "ReplicaPairId": {"Fn::GetAtt": ["<复制对逻辑ID>", "ReplicaPairId"]}
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": {"Fn::GetAtt": ["<复制对逻辑ID>", "DiskId"]}
    }
  }
}
```

条件化启用（通用 ROS 能力，不是 EBS 的全局限制）：需要按环境或模式选择资源时，常用模式是一个必填字符串参数配 `AllowedValues`，每个取值对应一个 `Fn::Equals` 条件（第一个操作数 `Ref` 该参数，第二个操作数为对应枚举值），资源与输出通过 `Condition` 挂接相应条件。参数名、条件名与枚举值由用户场景决定，本页不固化；写法详见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)的条件部署章节。

## 复制对资源的输入约束

`ALIYUN::EBS::DiskReplicaPair` 的下列字段均为 `Properties` 的直接子属性；官方摘要未给出嵌套配置对象。

| 属性 | 类型 | 必填 | 约束与启用条件 |
| --- | --- | --- | --- |
| `DiskId` | string | 是 | 生产站点主盘 ID |
| `SourceZoneId` | string | 是 | 生产站点所属可用区 ID |
| `DestinationDiskId` | string | 是 | 灾备站点备盘 ID |
| `DestinationRegionId` | string | 是 | 灾备站点所属地域 ID |
| `DestinationZoneId` | string | 是 | 灾备站点所属可用区 ID |
| `Bandwidth` | integer | 否 | 异步复制带宽，单位 Kbps；AllowedValues：`10240`、`20480`、`51200`、`102400`；官方示例：10240 Kbps 即 10 Mbps（其余档位换算未经官方给出，不外推） |
| `Description` | string | 否 | 复制关系描述；2~256 个英文或中文字符；不能以 `http:/` 开头（摘要在此截断，完整前缀限制以官方类型定义为准） |
| `DiskReplicaPairName` | string | 否 | 复制关系名称；2~128 个字符，须以字母或中文开头（摘要截断，其余字符集规则以官方类型定义为准） |
| `PaymentType` | string | 否 | 资源付费类型；摘要未给出枚举值与默认值，使用前查询官方 schema |
| `Period` | integer | 条件必填 | 购买时长；AllowedValues：`1`、`2`、`3`、`6`、`12`、`24`、`36`、`60`；预付费时必填（官方表述见下方易错差异）；时长单位由 `PeriodUnit` 指定 |
| `PeriodUnit` | string | 否 | 购买时长单位；AllowedValues 仅 `Month`；默认值 `Month` |
| `RPO` | integer | 否 | RPO 值（官方描述为一致性组设置的 RPO），单位秒；当前仅支持 `900` |
| `ResourceGroupId` | string | 否 | 资源组 ID |
| `Tags` | list | 否 | 完整路径 `Properties.Tags`；最多 20 项（Length.Max = 20）；列表项内部结构摘要未给出，使用前查官方 schema |

易错差异：官方摘要对 `Period` 的条件必填写作“ChargeType = PrePay 时必填”，而本资源的 ROS 付费属性名为 `PaymentType`，属性列表中未列出 `ChargeType`（API 侧参数名）。条件必填的确切字段名与取值应以官方 schema/文档核对，不得凭摘要措辞、字段名或 API/SDK 参数名推断联动关系或 ROS 层级；`PaymentType` 枚举未确认前不得臆造取值。

嵌套层级说明：`Properties.Tags` 是列表；如需填写列表项字段，应写明完整路径 `Properties.Tags[n].<字段>` 并以官方 schema 确认项结构。常用嵌套字段须核对所属资源与完整属性路径，区分 `Properties`、配置对象与列表项。

## 复制对加入一致性组资源（DiskReplicaPairAddition）

`ALIYUN::EBS::DiskReplicaPairAddition` 把一个已存在的异步复制对加入一个已存在的复制对一致性组（replication pair-consistent group），建立成员关系；不创建云盘、复制对或一致性组。下列字段均为 `Properties` 的直接子属性，官方摘要未给出嵌套配置对象；离线官方摘要仅覆盖这两个属性，其他部署模式的条件必选项应依据该资源类型的官方定义核对，不得凭 `ALIYUN::EBS::DiskReplicaPair` 的字段或 API/SDK 参数推断本资源的属性与层级。

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `ReplicaGroupId` | string | 是 | 复制对一致性组（replication pair-consistent group）的 ID，须指向已存在的一致性组 |
| `ReplicaPairId` | string | 是 | 要加入组的复制对 ID，须指向已存在的复制对；可调用 API `DescribeDiskReplicaPairs` 查询已有复制对 ID，或经 `Fn::GetAtt` 取自本模板已声明 `ALIYUN::EBS::DiskReplicaPair` 资源的 `ReplicaPairId` 输出 |

可引用输出属性：仅 `ReplicaGroupId`、`ReplicaPairId` 两个，属性名区分大小写、逐字取自本资源清单，须经 `Fn::GetAtt` 从已声明的该资源获取；复制对资源与数据源资源的 14 属性清单不适用于本类型。`ReplicaPairId` 在本类型中既是必填输入也是输出属性；而在 `ALIYUN::EBS::DiskReplicaPair` 中它仅是输出属性，不是输入属性。`Ref` 该资源的返回值未在离线摘要中给出，需要以 `Ref` 取资源标识时，先查询官方 schema 确认。

加入前，复制对和一致性复制组均须处于已创建或已停止状态，生产与容灾两端的地域和可用区须分别匹配。 [创建并启动一致性复制组](https://help.aliyun.com/zh/ecs/user-guide/create-a-replication-pair-consistent-group)

完整示例（原生 ROS JSON，最小形态）：适用于已经满足上述加入条件、只需建立成员关系的场景。逻辑 ID `Primary`、参数名 `PrimaryReplicaGroupId` / `PrimaryReplicaPairId`、输出名 `PrimaryResult` 为特定公开任务的逐字要求，仅在该任务中照用，不构成命名建议；两个参数均为 `String`、无默认值，由调用方提供；每个资源显式写出 `Properties`，仅使用指定资源、属性和输出，不补齐可选默认值，也不引入任务未要求的条件或元数据：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryReplicaGroupId": {"Type": "String"},
    "PrimaryReplicaPairId": {"Type": "String"}
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::EBS::DiskReplicaPairAddition",
      "Properties": {
        "ReplicaGroupId": {"Ref": "PrimaryReplicaGroupId"},
        "ReplicaPairId": {"Ref": "PrimaryReplicaPairId"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Fn::GetAtt": ["Primary", "ReplicaPairId"]}
    }
  }
}
```

说明：`ReplicaGroupId` 与 `ReplicaPairId` 分别经 `Ref` 绑定对应参数，两个参数名相近，不得互换绑定；输出 `PrimaryResult` 用 `{"Fn::GetAtt": ["Primary", "ReplicaPairId"]}` 返回加入组的复制对 ID。若复制对尚不存在，先另行声明 `ALIYUN::EBS::DiskReplicaPair` 并引用其输出。本例仅支撑模板生成与离线校验，不证明一致性组与复制对的状态、权限或可部署性。

最小条件控制与输出引用片段（通用 ROS 能力，不是 EBS 或该资源的全局限制；仅当任务明确要求按取值或环境条件启用时才引入。`<...>` 为占位符，须替换为用户指定的逻辑 ID、参数名、条件名与取值；仅示意结构，非完整模板，`ROSTemplateFormatVersion` 与 `Parameters` 声明从略）：

```json
{
  "Conditions": {
    "<条件名>": {"Fn::Equals": [{"Ref": "<模式参数>"}, "<启用取值>"]}
  },
  "Resources": {
    "<加入组逻辑ID>": {
      "Type": "ALIYUN::EBS::DiskReplicaPairAddition",
      "Condition": "<条件名>",
      "Properties": {
        "ReplicaGroupId": {"Ref": "<一致性组ID参数>"},
        "ReplicaPairId": {"Ref": "<复制对ID参数>"}
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": {"Fn::GetAtt": ["<加入组逻辑ID>", "ReplicaPairId"]}
    }
  }
}
```

要点：模式参数、`AllowedValues` 与 `Fn::Equals` 操作数顺序沿用上方“条件化启用”段的通用模式，条件名、参数名与枚举值由用户场景决定，本页不固化。输出引用带 `Condition` 的资源时，为输出挂接相同 `Condition`，避免条件不成立时引用不存在的资源；输出 `Value` 的 `Fn::GetAtt` 属性名须在该资源可用输出属性之内（本类型仅 `ReplicaGroupId`、`ReplicaPairId`）。用户明确要求为每个环境值声明条件时，即使某条件未被资源或输出引用，也逐项写入并保留，不得以“未使用”为由删除。上面的完整示例未要求条件控制，故不含 `Conditions`。条件部署的完整写法另见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md) 的条件部署章节。

扩展为完整模板时的输入核对：把上述片段补成完整模板时，`ROSTemplateFormatVersion` 写 `2015-09-01`，并在 `Parameters` 中声明片段引用的每个参数——模式参数为 `String`、必填、不设 `Default`，`AllowedValues` 按用户给定的取值与顺序逐字列出；一致性组 ID 与复制对 ID 参数同为 `String`、无默认值，由调用方提供。资源与输出的 `Condition` 只能引用 `Conditions` 中已声明的条件名，条件名、参数名与枚举取值逐字取自用户要求。扩展只增加参数声明与条件控制，`Properties` 绑定与输出 `Fn::GetAtt` 表达式沿用上方最小形态完整示例（本类型可用输出仅 `ReplicaGroupId`、`ReplicaPairId`）；任务未要求条件控制时不引入 `Conditions`，直接使用该最小形态完整示例。

## 数据源的输入约束

`DATASOURCE::EBS::DiskReplicaPair` 的属性位于 `Properties` 下：

| 属性 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `ReplicaPairId` | string | 是 | 要查询的复制对 ID，须指向已存在的复制对（可来自本模板托管资源的 `ReplicaPairId` 输出，或由参数传入） |
| `RefreshOptions` | string | 否 | 栈更新时数据源资源的刷新策略；AllowedValues：`Always`、`Never`；`Never` 表示栈更新时从不刷新数据源资源（摘要截断，`Always` 的完整语义与默认值以官方文档为准） |

## 可引用输出属性

两类资源提供相同的 14 个输出属性（分别经各自官方页面核对），可用 `Fn::GetAtt` 获取（只能以已声明资源为目标）：

`Bandwidth`、`CreateTime`、`Description`、`DestinationDiskId`、`DestinationRegionId`、`DestinationZoneId`、`DiskId`、`DiskReplicaPairName`、`PaymentType`、`RPO`、`ReplicaPairId`、`ResourceGroupId`、`SourceZoneId`、`Tags`

- 属性名区分大小写，必须逐字取自上述清单；清单外属性不可引用。需要清单外字段或怀疑版本差异时，先查目标官方 schema 确认，再写入模板。
- 输出 `DiskId` 返回主盘 ID，不是复制对 ID；复制对 ID 用 `ReplicaPairId`。
- 对 `ALIYUN::EBS::DiskReplicaPair`，`CreateTime` 与 `ReplicaPairId` 仅是输出属性，不是输入属性；对 `DATASOURCE::EBS::DiskReplicaPair`，`ReplicaPairId` 既是必填输入也是输出。
- 两类资源 `Ref` 的返回值未在离线摘要中给出；需要以 `Ref` 取资源标识时，先查询官方 schema 确认。
- 上述 14 属性清单仅适用于 `ALIYUN::EBS::DiskReplicaPair` 与 `DATASOURCE::EBS::DiskReplicaPair`；`ALIYUN::EBS::DiskReplicaPairAddition` 仅提供 `ReplicaGroupId`、`ReplicaPairId` 两个输出属性，不得套用本清单（见[复制对加入一致性组资源（DiskReplicaPairAddition）](#复制对加入一致性组资源diskreplicapairaddition)）。

## 通用模板编写规则

以下规则适用于生成或修改任何业务模板，不限于 EBS：

1. 逻辑 ID 与用户指定内容逐字保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；本页占位符不是命名建议。用户指定的参数名、条件名、枚举取值及顺序、要求保留的声明（包括未被资源或输出引用的条件）必须原样保留，不得以“未使用”等理由自行省略或删除；未授权改动的部分必须保留。
2. `Ref` 的合法目标：模板中已声明的资源、已声明的参数，以及受支持的 ROS 伪参数。使用前逐项核对目标已在模板中声明（伪参数须为 ROS 支持项）。
3. `Fn::GetAtt` 的合法目标：仅限已声明资源的合法输出属性，写法 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`；属性名必须属于该资源类型的可用输出属性清单。参数与伪参数不能作为被取属性的资源。两个运算符的合法目标集合不同，须分别核对，不得混用或合并为同一组目标。
4. 最小属性补齐：仅补充用户明确要求、必填或条件必填的属性，不主动补齐可选默认值（如 `Bandwidth`、`PeriodUnit`、`RPO`、`ResourceGroupId`、`Tags`、`RefreshOptions`）。用户以文字明确指定的模式、版本或规格，即使等于服务默认值，也要显式写入对应 ROS 属性，并在回读时确认无遗漏。常用可选能力可以介绍并说明启用条件（如预付费才需要 `Period`），但仅在用户要求或满足启用条件时写入。
5. 显式结构：每个资源显式写出 `Properties` 对象；条件分支在 `Conditions` 中定义（如 `Fn::Equals` 比较参数取值），资源与输出通过 `Condition` 关联。参数元数据 `AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内（完整路径 `Parameters.<参数名>.AssociationProperty` / `Parameters.<参数名>.AssociationPropertyMetadata`），只按用户指定的字段和值填写，不添加未经确认的元数据。
6. 未确认字段：任务必需但本页与摘要未覆盖的字段（如 `PaymentType` 枚举、`Tags` 列表项结构、`Ref` 返回值、截断的命名规则），应查询目标资源类型的官方 schema（`GetResourceType` 或官方文档）；仍无法确认时，在交付说明中显式说明未确认，不得猜测取值或层级。
7. 约束按资源类型适用：本页字段约束仅适用于对应资源类型；修改既有模板时不得据此删除或改写非目标资源。某一任务指定的资源模式、条件名或枚举值只适用于该任务，不得推广为产品的全局限制。

## 查询顺序与临时失败重试

1. 先读本页与 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，再核对随任务提供的离线官方知识，确认资源类型、必填属性、枚举与输出。
2. 未覆盖或存疑字段：查询目标为 ROS `GetResourceType` 官方 schema，技能约定写法 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`。工具可用性以当前环境实际工具列表为准：离线模板生成环境可能只提供 `aliyun_api_doc` 而没有 `aliyun_api`，应选用列表中可用的查询工具，不得调用列表中不存在的工具。用 `aliyun_doc_search` 检索官方使用说明（ROS 类目 `category_id=28850`）；摘要不足且网络可用时，用 `web_fetch` 获取完整官方文档确认截断或未覆盖字段。
3. 临时故障重试：API 元数据暂时不可用、文档检索域名解析失败等属临时错误。短暂等待后对同一调用重试一次；仍失败则如实报告临时失败，改用已确认的离线知识继续，不得把该 API 当作不支持，也不得据失败结果臆造字段约束。
4. 来源 URL 仅记录出处；离线环境下不需要也不应尝试联网抓取。

## 校验与适用边界

必要离线校验：
- 模板可解析（JSON/YAML 语法合法），`ROSTemplateFormatVersion` 为 `2015-09-01`，资源 `Type` 正确。
- 必填与条件必填属性齐全；取值落在 AllowedValues 或官方枚举、范围内（`Bandwidth`、`Period`、`PeriodUnit`、`RPO`、`RefreshOptions`、`Tags` 数量上限）。
- 对 `ALIYUN::EBS::DiskReplicaPairAddition`：`ReplicaGroupId` 与 `ReplicaPairId` 均必填且绑定用户指定的对应参数；其输出仅可取 `ReplicaGroupId` 或 `ReplicaPairId`。
- 逐项核对 `Ref` / `Fn::GetAtt`：目标已声明、属性在可用清单内、用户指定逻辑 ID 逐字一致。
- 每个属性绑定的参数须与用户为该属性指定的参数一一对应；名称相近的参数（如地域与可用区）不得互换。
- 条件引用一致；用户要求保留的声明齐全，未被以“未使用”为由删除。
- 输出仅引用合法属性；交付前回读已写入的文件，交付说明中回显的模板必须与文件内容逐项一致，防止转写偏差。

云端校验边界：
- `ValidateTemplate` 等云端校验依赖 API 与网络可用；离线校验通过不代表云端校验通过。
- 模板生成与离线校验不证明库存、权限、可部署性或运行时健康；不得在交付说明中宣称这些已验证。

摘要截断或未覆盖项（`Description` 完整前缀限制、`DiskReplicaPairName` 其余字符集、`PaymentType` 枚举、`Period` 条件必填的确切字段名与取值、`RefreshOptions` 的 `Always` 语义与默认值、`Tags` 列表项结构、`Ref` 返回值）使用前应以官方来源确认。

## 官方来源

- `ALIYUN::EBS::DiskReplicaPair`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapair#concept-0ab3310
- `ALIYUN::EBS::DiskReplicaPairAddition`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapairaddition#concept-08d537b
- `DATASOURCE::EBS::DiskReplicaPair`：https://help.aliyun.com/zh/ros/developer-reference/datasource-ebs-diskreplicapair
- 本页字段约束依据上述官方文档与官方 GetResourceType 属性摘要整理；来源 URL 仅记录出处，无需联网获取。
