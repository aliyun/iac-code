# 邮件推送（DirectMail）ROS 参考

本页位置：`knowledge://clouds/aliyun/products/directmail/directmail.md`。适用于在阿里云 ROS 模板中创建邮件推送发信域名（`ALIYUN::DirectMail::Domain`）、查询已有域名信息（`DATASOURCE::DirectMail::Domain`）并把域名属性用作模板输出，支撑模板生成与离线校验。字段依据离线官方资源目录与 `GetResourceType` 属性摘要整理，来源见文末；未覆盖字段、取值范围或版本差异应查询目标官方 schema 确认，不得臆造。本页不宣称域名归属、DNS 解析生效、账号权限、库存、部署或运行时健康已验证。

## 资源导航

| 资源类型 | 用途 |
| --- | --- |
| `ALIYUN::DirectMail::Domain` | 创建发信域名 |
| `DATASOURCE::DirectMail::Domain` | 按域名 ID 查询已存在发信域名的信息，不创建域名 |

相关页面（共享 Wiki）：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)（常用函数、条件部署等通用写法）；[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（`AssociationProperty`、`Label`、参数分组）。

## 资源关系与典型场景

- 数据源查询依赖目标域名已存在，分两种情形：
  - 查询同一模板新建的域名：数据源 `Properties.DomainId` 用 `{"Fn::GetAtt": ["<域名资源逻辑ID>", "DomainId"]}` 引用域名资源，既提供取值又建立隐式依赖（先创建域名，再执行查询）。
  - 查询模板外已有域名：`DomainId` 由调用方通过参数传入，如 `{"Ref": "<域名ID参数名>"}`。
- 典型场景：创建发信域名 → 数据源按 `DomainId` 查询 → 查询结果作为模板输出。资源 → 数据源 → 输出链路上，每个 `Fn::GetAtt` 的属性名都应在对应资源的[共用返回值](#共用返回值)列表中逐项对照核实。
- 易错点：数据源的必填查询输入是 `DomainId` 而非 `DomainName`；数据源本身不创建域名。

最短局部示例（逻辑 ID、参数名、输出名均为占位符，实际生成时必须逐字替换为用户指定的名称）：

```json
{
  "Resources": {
    "<域名资源逻辑ID>": {
      "Type": "ALIYUN::DirectMail::Domain",
      "Properties": { "DomainName": { "Ref": "<域名参数名>" } }
    },
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::DirectMail::Domain",
      "Properties": { "DomainId": { "Fn::GetAtt": ["<域名资源逻辑ID>", "DomainId"] } }
    }
  },
  "Outputs": {
    "<输出名>": { "Value": { "Fn::GetAtt": ["<数据源逻辑ID>", "DomainId"] } }
  }
}
```

## ALIYUN::DirectMail::Domain（创建发信域名）

用途：创建邮件推送发信域名。属性完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`：

| 属性 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `DomainName` | string | 是 | 域名名称。可为字面量，或通过 `Ref` 引用已声明的 String 参数。摘要未给出长度、格式等约束；需要精确校验规则时查询官方 schema。 |

离线摘要确认的输入属性仅 `DomainName`；任务需要其他属性时，先查询目标官方 schema 确认后再写入，不得凭印象添加。返回值见[共用返回值](#共用返回值)。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-domain#concept-f465378

## DATASOURCE::DirectMail::Domain（查询已有域名）

用途：按域名 ID 查询一个已存在的发信域名，本身不创建域名，常用于把域名信息作为模板输出。属性完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`：

| 属性 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `DomainId` | string | 是 | 要查询的域名 ID，必须指向已存在的域名。同模板创建的域名可经 `Fn::GetAtt` 取其 `DomainId` 传入。 |
| `RefreshOptions` | string | 否 | 资源栈更新时数据源资源的刷新策略。AllowedValues：`Always`、`Never`；`Never` 表示栈更新时不刷新该数据源。`Always` 的完整刷新语义摘要未展开，以官方文档为准。 |

`RefreshOptions` 为可选能力：仅在用户要求或场景需要控制更新时的刷新行为时显式写入，不主动补默认值。返回值与 `ALIYUN::DirectMail::Domain` 完全相同，见[共用返回值](#共用返回值)。

来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domain

## 共用返回值

按官方摘要，两类资源的可用输出属性（`Fn::GetAtt` 可取属性）一致，共 18 项（保留原文拼写 `TracefRecord`）：

`CnameAuthStatus`、`CnameConfirmStatus`、`CnameRecord`、`CreateTime`、`DefaultDomain`、`DnsMx`、`DnsSpf`、`DnsTxt`、`DomainId`、`DomainName`、`DomainType`、`IcpStatus`、`MxAuthStatus`、`MxRecord`、`SpfAuthStatus`、`SpfRecord`、`TlDomainName`、`TracefRecord`。

- `DomainId` 为域名 ID，常用于模板输出，或作为 `DATASOURCE::DirectMail::Domain` 的必填输入，形成资源到数据源的引用链；`DomainName` 也常用于输出；DNS 校验记录类属性（如 `CnameRecord`、`MxRecord`、`SpfRecord`）可按需输出。
- `Fn::GetAtt` 的属性名必须逐项落在上述列表内；各字段具体含义与未列出属性的取值以官方文档/schema 为准，使用前确认。

## 引用与命名规则（通用）

- 用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID；不得自行改名、添加后缀或用示例名称替代。本页占位符不是可用命名。
- `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：仅已声明资源的合法属性（形如 `["<资源逻辑ID>", "<属性名>"]`）；不能把参数或伪参数作为被取属性的资源。
- 两个运算符的合法目标集合不同，须分别核对，不得混用或合并为同一组目标。

## 模板编写通用规则

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `RefreshOptions`）可以介绍，但须说明启用条件，仅在用户要求或场景明确需要时启用并按合法值填写。
- 用户以文字明确指定的资源模式、版本或规格，应显式写入对应 ROS 属性，即使取值等于服务默认值。
- 用户要求参数由调用方提供时，参数不设置 `Default`。
- `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内（完整路径如 `Parameters.<参数名>.AssociationProperty`），仅按用户指定的字段和值填写。
- 修改既有模板时，保留用户指定命名及所有未授权改动的部分；本页资源约束仅适用于涉及的资源类型，不据此删除既有非目标资源。
- 若用户限定仅使用指定资源与输出，模板不得额外添加其他资源或输出；该限制来自用户要求，不是产品全局约束。
- 任务必需但本页未覆盖或无法确认的字段，应查询目标官方 schema（ROS `GetResourceType` 或对应官方文档页）；仍无法确认时在交付说明中明示，不臆造参数值。

## 条件资源与输出（通用模式）

- 需要按开关参数决定是否创建/查询时，常见做法是字符串参数加 `AllowedValues`，在 `Conditions` 中用 `Fn::Equals` 比较开关参数的 `Ref` 与指定值，例如 `{"Fn::Equals": [{"Ref": "<开关参数名>"}, "<环境值>"]}`。
- `Condition` 字段可分别设置在资源条目（`Resources.<逻辑ID>.Condition`）和输出条目（`Outputs.<输出名>.Condition`）上，取值必须是已声明的条件名；受条件控制的资源，其相关输出应带相同 `Condition`，避免条件不成立时输出引用不存在的资源。
- 条件名、参数名、逻辑 ID 均按用户指定逐字使用。

## 离线校验清单与易错点

校验清单：

- 模板可解析为 JSON，资源类型拼写正确。
- 每个资源显式给出 `Properties`，必填属性齐全：`ALIYUN::DirectMail::Domain` 的 `DomainName`、`DATASOURCE::DirectMail::Domain` 的 `DomainId`。
- `Ref` / `Fn::GetAtt` 的目标均已声明，且符合上文各自的合法目标规则；`Fn::GetAtt` 的属性名在对应资源的共用返回值列表内。
- `Condition` 引用的条件已在 `Conditions` 中声明，条件资源与相关输出的条件一致。
- 用户指定的逻辑 ID、参数名、输出名与引用表达式逐字一致；文字指定的模式、版本或规格已落实到对应 ROS 属性（即使等于服务默认值也显式写入）。逐项复核表达式时，用户约束优先于本页示例写法。
- 模板输出字段可对照共用返回值列表逐项核实。

易错点：

- 把数据源当作创建域名使用；`DomainId` 指向尚未创建的域名；误用 `DomainName` 作为数据源查询输入。
- 对参数或伪参数使用 `Fn::GetAtt`。
- 擅自更改用户指定的逻辑 ID，或把 `Ref` 与 `Fn::GetAtt` 的合法目标混为一谈。

以上仅为模板生成与离线校验结论，不宣称库存、权限、部署或运行时健康已验证。

## 查询顺序与临时故障处理

1. 先查本页与随任务提供的离线官方产品摘要。
2. 字段未覆盖、取值范围不明或存在版本差异时，查询 ROS `GetResourceType` 资源 schema 或官方文档对应资源页。
3. API 元数据或文档搜索出现临时故障（如元数据暂不可用，错误信息 `temporarily unavailable`、域名解析失败）时，短暂等待后对同一调用重试一次；仍失败则如实报告临时故障并继续离线校验，不得据此判定该 API 不受支持，并在交付说明中注明未能在线核实的范围。

## 官方来源

- `ALIYUN::DirectMail::Domain`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-domain#concept-f465378
- `DATASOURCE::DirectMail::Domain`：https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domain

本页属性与输出列表依据上述官方页面的离线摘要核对；URL 记录出处，本页不要求联网抓取。