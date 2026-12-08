# DDoS 防护 ROS 资源参考

页面地址：`knowledge://clouds/aliyun/products/ddos/ddos.md`。本页适用于生成与离线校验涉及 DDoS 防护的阿里云 ROS 原生模板（`ROSTemplateFormatVersion` 为 `2015-09-01`），覆盖 `ALIYUN::DDoSPro::Port`（DDoS 高防实例端口转发规则）与 `ALIYUN::DDoS::Policy`（防护策略）两类资源。字段按会话离线提供的官方 ROS `GetResourceType` 属性摘要整理（见文末来源），仅覆盖已核实字段。本页只支撑模板生成与离线语法、结构校验，不宣称库存、配额、权限、云端部署或运行时健康已验证。

导航：[产品知识导航](knowledge://clouds/aliyun/products/index.md) · [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md) · [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 资源概览

| 资源类型 | 用途 | 必填属性 | 已核实输出属性（`Fn::GetAtt`） |
| --- | --- | --- | --- |
| `ALIYUN::DDoSPro::Port` | 在既有 Anti-DDoS Pro / Anti-DDoS Premium（高防）实例上声明一条端口转发规则，把前端协议/端口的流量转发到源站服务器列表；不创建实例 | `InstanceId`、`FrontendProtocol`、`RealServers` | `FrontendPort` |
| `ALIYUN::DDoS::Policy` | 声明一条防护策略，按 `Type` 区分策略类型，可维护黑名单、白名单与策略配置内容 | `PolicyName`、`Type` | `Content`、`PolicyId`、`PolicyName`、`Type` |

## ALIYUN::DDoSPro::Port（端口转发规则）

属性路径均位于该资源的 `Properties` 下：

| 属性路径 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.FrontendProtocol` | string | 是 | 前端协议，`AllowedValues: ["tcp", "udp"]` |
| `Properties.InstanceId` | string | 是 | 转发规则所属 Anti-DDoS Pro / Anti-DDoS Premium 实例的 ID；实例须已存在 |
| `Properties.RealServers` | list | 是 | 源站服务器 IP 地址数组，列表项为源站 IP；`Length.Min=0`、`Length.Max=20` |
| `Properties.FrontendPort` | string | 否 | 转发端口，取值 0–65535；需要显式指定转发端口时填写 |
| `Properties.BackendPort` | string | 否 | 源站端口，取值 0–65535；需要显式指定源站端口时填写 |

- 已核实输出属性仅 `FrontendPort`；需要其他属性时先查官方 schema，不得使用未核实属性。
- 易错点：`FrontendPort`/`BackendPort` 的 schema 类型为 string，不是数值类型，应按字符串写入；`RealServers` 是列表属性，经参数传入时常用 `Type: Json` 的参数承载并经 `Ref` 引用；表外属性未核实，需要时查官方 schema。
- 来源：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddospro-port>

## ALIYUN::DDoS::Policy（防护策略）

属性路径均位于该资源的 `Properties` 下：

| 属性路径 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.PolicyName` | string | 是 | 策略名称 |
| `Properties.Type` | string | 是 | `AllowedValues: ["default", "l3", "l4"]`；`default` 为默认防护策略，`l3` 为 IP 防护策略；`l4` 的描述在离线摘要中被截断，完整语义以官方文档/schema 为准 |
| `Properties.ActionType` | string | 否 | 操作类型，仅场景要求对应操作时填写；`AllowedValues` 为整数枚举 `[10, 11, 12, 13, 20, 21, 22, 23, 30, 31, 32, 34, 40, 41, 42, 50, 51, 52, 60, 61, 62, 63]`；已核实语义：`10` 修改策略名称、`11` 修改白名单及白名单超时，其余取值说明在摘要中被截断 |
| `Properties.BlackIpList` | list | 否 | 黑名单列表，需要黑名单时填写；`Length.Min=0`、`Length.Max=1999` |
| `Properties.WhiteIpList` | list | 否 | 白名单 IP 列表，需要白名单时填写；`Length.Min=0`、`Length.Max=1999` |
| `Properties.Content` | map | 否 | 策略配置内容，属配置对象而非列表，需要下发策略配置时填写；内部键结构未在摘要中覆盖，使用前必须查询官方 schema，不得臆造子字段名或层级 |

- 已核实输出属性：`Content`、`PolicyId`、`PolicyName`、`Type`。
- 易错点：`ActionType` 声明类型为 string 而枚举为整数，取值写法填写前必须按官方 schema 确认，不得发明枚举外取值；黑/白名单各最多 1999 项；`Content`（map）不要与列表字段混淆。
- 来源：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddos-policy>

## 资源关系与依赖

- Port 依赖既有高防实例：`Properties.InstanceId` 指向转发规则所属实例，本资源不创建实例。摘要未包含高防实例资源类型，实例 ID 由参数传入；若用户模板已声明实例资源，`Ref` 可以引用该已声明资源（其类型与属性需另行核实）。
- 在已核实的属性范围内，Port 与 Policy 之间不存在直接的属性级互引字段（Port 不接收策略 ID，Policy 不接收端口或实例绑定字段），二者是场景级组合：端口接入负责转发，防护策略负责防护配置。不得虚构跨资源的属性级 `Ref` / `Fn::GetAtt` 依赖；若策略需关联具体实例或端口，应先查询官方 schema 确认承载字段（如 `Content` 的子字段）。
- 组合依赖用通用 ROS 机制表达：`Ref` 共享已声明参数；确有创建顺序要求时用 `DependsOn` 显式声明；`Outputs` 引用已声明资源及其已核实属性。
- 不得凭字段名或 API/SDK 参数推断 ROS 层级或引用关系；区分 `Properties`、配置对象与列表项，嵌套字段以官方 schema 为准。

## 命名与引用通用规则

- **逻辑 ID 逐字保留**：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用本页示例名称替代。用户明确指定的参数名、输出名与引用表达式同样逐项保留；即使本页示例使用另一种有效写法，也按用户约束输出。本页示例中的名称均为占位符，不构成命名建议。
- **Ref**：可以引用已声明资源、已声明参数或支持的 ROS 伪参数（如 `ALIYUN::StackId`）。
- **Fn::GetAtt**：只能获取已声明资源的合法属性，第一个元素必须是已声明资源的逻辑 ID，属性名必须在该资源已核实的可用输出属性列表内；参数与伪参数不能作为被取属性的资源。两个运算符的合法目标集合不同，分别适用，不得合并或混用。
- **属性补齐**：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `FrontendPort`/`BackendPort`、`BlackIpList`/`WhiteIpList`、`Content`）仅在用户要求或满足启用条件时写入。用户用文字明确指定的模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- **既有模板边界**：本页资源约束仅适用于本次涉及的资源，不据此删除或改动既有非目标资源；用户指定的命名及未授权改动的部分必须保留。
- **参数与描述性元数据**：`NoEcho`、`Description`、`Label`、`AssociationProperty`/`AssociationPropertyMetadata` 等按用户/题面明确要求逐项填写，不自行增减；`Description`（模板、参数、资源或输出的描述）与 `Label` 等描述性元数据仅在用户/题面明确要求时写入，题面限定仅使用指定资源、参数与输出时不额外添加；`AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内。
- **未核实字段**：任务必需但本页未确认的字段，应查询目标官方 schema；仍无法确认时在交付中如实说明，不得编造取值。

## 参数与条件

- 用户要求参数全部由调用方提供时，不为参数设置 `Default`。ROS 参数 schema 没有 `Required` 字段：参数的“必填”语义通过不设置 `Default` 表达（无默认值时调用方必须提供），不得向参数定义添加 `Required: true` 等 schema 外字段；参数定义只使用 ROS 参数 schema 支持的字段，存疑时查询官方模板参数文档。敏感值（如源站地址列表）以参数传入，是否设置 `NoEcho: true` 以用户/题面明确要求为准，不作为全局默认。
- `AllowedValues` 的取值与顺序按用户指定逐项落实。
- 条件创建：在 `Conditions` 中定义条件（常用 `Fn::Equals`，第一个操作数 `Ref` 环境参数，第二个操作数为对应环境值），资源与输出通过 `"Condition": "<条件名>"` 关联；条件名、参数名与环境值按用户要求逐字保留。最短局部结构（占位符）：

```json
{
  "Conditions": {
    "<ConditionName>": {
      "Fn::Equals": [{ "Ref": "<EnvParamName>" }, "<EnvValue>"]
    }
  }
}
```

- `Condition` 挂载位置：资源定义内与 `Type`/`Properties` 同层，输出定义内与 `Value` 同层，不得写入 `Properties` 内部；条件名必须已在 `Conditions` 中定义。输出引用条件创建的资源时，为该输出附加相同条件，避免资源未创建时输出取值失败。最短局部结构（占位符）：

```json
{
  "Resources": {
    "<ResourceLogicalId>": {
      "Type": "ALIYUN::DDoS::Policy",
      "Condition": "<ConditionName>",
      "Properties": {
        "PolicyName": { "Ref": "<PolicyNameParam>" },
        "Type": { "Ref": "<PolicyTypeParam>" }
      }
    }
  },
  "Outputs": {
    "<OutputName>": {
      "Condition": "<ConditionName>",
      "Value": { "Fn::GetAtt": ["<ResourceLogicalId>", "PolicyId"] }
    }
  }
}
```

## 典型场景示例：端口接入 + 防护策略

同一模板中同时声明端口转发规则与防护策略的最短局部示例，`<...>` 均为占位符，实际交付时替换为用户指定的逻辑 ID 与参数名并逐字保留。仅声明必填属性；`DependsOn` 演示资源间顺序依赖写法，仅在场景确有创建顺序要求时保留；需要显式指定转发/源站端口时再补 `Properties.FrontendPort` / `Properties.BackendPort`（string，0–65535），否则省略。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<ProtocolParam>": { "Type": "String" },
    "<InstanceIdParam>": { "Type": "String" },
    "<RealServersParam>": { "Type": "Json" },
    "<PolicyNameParam>": { "Type": "String" },
    "<PolicyTypeParam>": { "Type": "String" }
  },
  "Resources": {
    "<PortLogicalId>": {
      "Type": "ALIYUN::DDoSPro::Port",
      "Properties": {
        "FrontendProtocol": { "Ref": "<ProtocolParam>" },
        "InstanceId": { "Ref": "<InstanceIdParam>" },
        "RealServers": { "Ref": "<RealServersParam>" }
      }
    },
    "<PolicyLogicalId>": {
      "Type": "ALIYUN::DDoS::Policy",
      "DependsOn": "<PortLogicalId>",
      "Properties": {
        "PolicyName": { "Ref": "<PolicyNameParam>" },
        "Type": { "Ref": "<PolicyTypeParam>" }
      }
    }
  },
  "Outputs": {
    "<PortOutput>": { "Value": { "Ref": "<PortLogicalId>" } },
    "<PolicyIdOutput>": { "Value": { "Fn::GetAtt": ["<PolicyLogicalId>", "PolicyId"] } }
  }
}
```

- 引用链：参数经 `Ref` 进入两个资源的 `Properties`；`<PolicyLogicalId>` 通过 `DependsOn` 依赖 `<PortLogicalId>`；`Outputs` 分别引用 Port 资源（`Ref`）与 Policy 的 `PolicyId`（`Fn::GetAtt`，已核实输出属性）。
- `<ProtocolParam>` 取值须在 `tcp`/`udp` 枚举内；`<PolicyTypeParam>` 取值须在 `default`/`l3`/`l4` 枚举内；`<RealServersParam>` 为 `Json` 参数，承载源站 IP 数组（不超过 20 项）。
- 如需输出转发端口，可另加 `{"Fn::GetAtt": ["<PortLogicalId>", "FrontendPort"]}`，仅在用户要求时添加；资源与输出如需按环境条件创建，按「参数与条件」的模式附加 `Condition`。

## 查询顺序与临时失败处理

1. 先读本页与会话提供的离线官方知识；已覆盖字段直接使用，无需联网查询。
2. 未覆盖字段或截断语义（如 `Content` 子字段、`ActionType` 完整含义、`l4` 描述）查询 ROS `GetResourceType`：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<类型>"})` 或官方资源文档，再使用文档搜索。
3. `GetResourceType` 元数据临时不可用时：短暂等待后对同一调用重试一次；仍失败则按临时失败报告，不得据此判定 API 或资源不受支持。
4. 文档搜索出现 DNS 解析失败等临时网络故障时：重试或退回离线知识，不得当作该产品无文档。

## 交付前校验（离线）

1. 语法校验：模板先通过 JSON/YAML 解析；环境提供 `aliyun_api` 工具时，再调用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})` 做离线模板校验（`TemplateURL` 支持工作目录内的本地文件路径），失败则分析错误、修复后重试。工具不可用或 API 临时失败时，如实说明仅完成本地语法校验，不得宣称已通过 ROS 校验。
2. 逐项复核：必填属性齐全（Port 的 `FrontendProtocol`/`InstanceId`/`RealServers`，Policy 的 `PolicyName`/`Type`）；枚举值合法（`tcp`/`udp`；`default`/`l3`/`l4`；`ActionType` 枚举）；列表长度不超限（`RealServers` ≤ 20，黑/白名单 ≤ 1999）；端口属性按字符串写入；每个 `Ref` 目标是已声明资源、已声明参数或支持的伪参数，每个 `Fn::GetAtt` 指向已声明资源且属性在其已核实输出列表内，`DependsOn` 与 `Condition` 的引用目标存在，且 `Condition` 挂载在资源/输出定义同层、条件名已在 `Conditions` 中定义；用户明确指定的逻辑 ID、参数名、输出名与引用表达式逐字一致，题面要求的元数据逐项落实；仅声明用户要求的资源、参数与输出，不额外添加。
3. 边界：以上仅证明模板生成与离线校验；部署结果、库存、权限与运行时健康不在验证范围。

## 未核实事项

使用前查询目标官方 schema/文档，无法确认时在交付中明确说明：`Content` 内部键结构；`ActionType` 完整枚举语义与取值写法；`Type` 取值 `l4` 的完整描述；Port 除 `FrontendPort` 外的输出属性；`Ref` 对各资源的具体返回值语义；高防实例资源类型及其属性。

## 官方来源

- `ALIYUN::DDoSPro::Port`：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddospro-port>
- `ALIYUN::DDoS::Policy`：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddos-policy>

字段与约束取自会话提供的离线官方 `GetResourceType` 属性摘要；来源 URL 记录出处，离线使用时无需联网抓取。摘要中被截断的说明以官方页面与实时 schema 为准。
