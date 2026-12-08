# 云解析PrivateZone（PVTZ）ROS 参考

本页路径：`knowledge://clouds/aliyun/products/pvtz/pvtz.md`。适用范围：在阿里云 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）中创建云解析PrivateZone 解析转发规则（`ALIYUN::PVTZ::Rule`）与查询既有转发规则（`DATASOURCE::PVTZ::Rule`）。字段、必填性与枚举依据官方资源文档及离线属性摘要核实（见文末来源）；本页仅支撑模板生成与离线校验，不代表库存、权限、部署结果或运行时健康已验证。其他 PVTZ 资源（Zone 本体、VPC 关联、解析端点等）本页未覆盖，涉及时先查询目标官方 schema。

导航：资源与用途 → 资源关系与创建顺序 → 常用字段与条件约束 → 通用引用与命名规则 → 转发规则示例 → 易错差异 → 校验与未确认字段 → 官方来源。
相关页面：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)（条件部署、常用函数、DependsOn）、[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（参数必填性、AssociationProperty、Label、分组）、[产品索引](knowledge://clouds/aliyun/products/index.md)。

## 资源与用途

- `ALIYUN::PVTZ::Rule`：创建解析转发规则，把 `ZoneName` 指定私有域名的 DNS 解析请求，经 `EndpointId` 指定的已有解析端点转发到 `ForwardIp` 指定的外部 DNS 服务器。`Type` 的唯一合法取值为 `OUTBOUND`（将 DNS 流量转发至一个或多个外部 IP 地址）。
- `DATASOURCE::PVTZ::Rule`：按 `RuleId` 查询一条已存在的转发规则，把规则属性输出给模板其他部分引用；只读，不创建或修改规则。

## 资源关系与创建顺序

- 先准备与目标 VPC 同地域的出站终端节点，再以其 ID 创建转发规则。设置规则的 VPC 生效范围后，再从关联 VPC 验证转发。`ZoneName` 填需要转发的域名。
- 离线摘要仅列出下述 5 个必填输入属性，未列出 VPC/Zone 引用类输入属性；不得凭输出属性名（如 `Vpcs`）推断额外输入属性。
- 同一模板内创建前置资源时，经 `Ref`/`Fn::GetAtt` 引用会由 ROS 自动推导创建顺序；无直接引用关系的先后顺序用 `DependsOn` 显式声明。以参数传入既有资源 ID 时，其存在性由调用方保证，模板无法校验。前置资源的类型与字段须先查官方资源文档或 ROS `GetResourceType` 核实，本页不引入未经核实的资源类型与取值。
- `DATASOURCE::PVTZ::Rule` 依赖目标规则已存在：`RuleId` 可指向栈外既有规则，或本栈已创建的规则。查询本栈新建规则时，`ALIYUN::PVTZ::Rule` 的 `Ref` 返回值未在本文来源中列出，先经官方资源文档或 `GetResourceType` 确认规则 ID 的获取方式再写引用；无法确认则在交付说明中注明，不得对未核实属性编写 `Fn::GetAtt`。

## 常用字段与条件约束

### ALIYUN::PVTZ::Rule

Properties 共 5 个属性，全部必填，须显式声明；离线摘要未列出其他可选属性：

| 属性 | 类型 | 约束与说明 |
| --- | --- | --- |
| `EndpointId` | String | 已有解析端点的 ID，端点须已存在 |
| `ForwardIp` | List | 转发目标 DNS 服务器列表。每项包含必填的 `Ip`（字符串）和 `Port`（整数），两者均属于 `Properties.ForwardIp` 的列表元素。 |
| `RuleName` | String | 转发规则名称 |
| `Type` | String | `AllowedValues: ["OUTBOUND"]`，唯一合法值；即使经参数传入，取值也必须满足该枚举 |
| `ZoneName` | String | 需要 DNS 流量转发的域名 |

输出属性（`Fn::GetAtt` 合法目标）：`CreateTime`、`EndpointId`、`EndpointName`、`ForwardIp`、`RuleName`、`Type`、`Vpcs`、`ZoneName`。该列表不含 `RuleId`，不得假设可获取未列出的属性；`Vpcs` 的嵌套结构未在来源中给出，使用前查询官方 schema。

### DATASOURCE::PVTZ::Rule

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `RuleId` | String | 是 | 唯一查询条件，目标转发规则的 ID，规则须已存在；schema 未提供其他过滤属性 |
| `RefreshOptions` | String | 否 | `Never`（默认）在更新栈时保留原结果，`Always` 会重新查询。 |

输出属性（`Fn::GetAtt` 合法目标）与 `ALIYUN::PVTZ::Rule` 相同：`CreateTime`、`EndpointId`、`EndpointName`、`ForwardIp`、`RuleName`、`Type`、`Vpcs`、`ZoneName`。典型用法是取 `EndpointId` 获得规则关联的端点 ID，供输出或其他资源引用。

## 通用引用与命名规则

- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref`/`Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
- `Ref` 的合法目标：已声明资源、已声明参数、支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：只能是已声明资源的合法输出属性（属性须在该资源的可用输出属性列表内）；参数与伪参数不能作为被取属性的对象。两个运算符的合法目标集合不同，不得合并混用。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `RefreshOptions`）可以介绍并说明启用条件，按需写入。
- 用户明确指定的取值即使等于服务默认值，也应显式写入对应 ROS 属性；用户指定的命名及未授权改动的部分必须保留。知识库示例与用户约束冲突时，以用户约束为准。
- 参数元数据（如 `NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata`）位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写，不自行增删；通用要求见 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 转发规则示例

创建转发规则，同时按调用方提供的 `ExistingRuleId` 查询一条既有规则。这两项独立执行。`ForwardTargets` 传入由 IP 地址和整数端口组成的对象列表。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "EndpointId": {
      "Type": "String"
    },
    "ForwardTargets": {
      "Type": "Json"
    },
    "RuleName": {
      "Type": "String"
    },
    "ZoneName": {
      "Type": "String"
    },
    "ExistingRuleId": {
      "Type": "String"
    }
  },
  "Resources": {
    "ForwardRule": {
      "Type": "ALIYUN::PVTZ::Rule",
      "Properties": {
        "EndpointId": {
          "Ref": "EndpointId"
        },
        "ForwardIp": {
          "Ref": "ForwardTargets"
        },
        "RuleName": {
          "Ref": "RuleName"
        },
        "Type": "OUTBOUND",
        "ZoneName": {
          "Ref": "ZoneName"
        }
      }
    },
    "ExistingRuleQuery": {
      "Type": "DATASOURCE::PVTZ::Rule",
      "Properties": {
        "RuleId": {
          "Ref": "ExistingRuleId"
        }
      }
    }
  },
  "Outputs": {
    "ExistingRuleEndpointId": {
      "Value": {
        "Fn::GetAtt": [
          "ExistingRuleQuery",
          "EndpointId"
        ]
      }
    }
  }
}
```

## 易错差异

- `Type` 只有 `OUTBOUND` 一个合法值，不要写入其他转发类型或当作自由字符串。
- `ALIYUN::PVTZ::Rule` 五个属性均必填，缺少任一项无法通过模板校验。
- 两类资源的输出属性列表都不含 `RuleId`，不能用 `Fn::GetAtt` 获取 `RuleId`；`RuleId` 是数据源的必填输入，与输出属性是两回事，不得混淆。
- `DATASOURCE::PVTZ::Rule` 不创建规则；规则尚未存在时不能靠数据源补齐，创建须用 `ALIYUN::PVTZ::Rule`。
- `ForwardIp` 是必填输入列表而非字符串，经 Json 参数整体传入时保持列表结构；`Vpcs` 是输出属性。两者的列表项/嵌套结构不得凭字段名或 API/SDK 参数推断 ROS 层级，须以官方 schema 为准。
- `RefreshOptions` 可选；不设置时不要主动补默认值。

## 校验与未确认字段

- 生成后回读模板文件，校验 JSON 语法与结构；环境可用时执行 ROS 云端模板校验：`aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})`，`TemplateURL` 支持当前工作目录内的本地文件路径。
- 逐项核对：必填属性齐全、取值在 `AllowedValues` 内、`Fn::GetAtt` 属性在对应资源输出列表中、`Ref`/`Fn::GetAtt` 目标与表达式同用户指定的逻辑 ID、参数、条件一致。
- 创建型规则的 `Fn::GetAtt` 属性表没有 `RuleId`。查询资源接收已有规则 ID。
- 瞬时故障重试：`GetResourceType` 元数据暂时不可用时，稍候对同一调用重试一次；仍失败则如实报告临时故障，不要据此判定该 API 不受支持。文档搜索出现名称解析失败（如 `[Errno -3]`）属临时网络问题，可重试或改用本页已核实的离线字段继续。
- 本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 官方来源

- `ALIYUN::PVTZ::Rule`（必填属性、`Type` 取值、输出属性）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4
- `DATASOURCE::PVTZ::Rule`（`RuleId`、`RefreshOptions`、输出属性）：https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule
- [内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)
