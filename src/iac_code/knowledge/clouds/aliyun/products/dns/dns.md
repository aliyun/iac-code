# 云解析 DNS 公网权威解析

本页地址：`knowledge://clouds/aliyun/products/dns/dns.md`。适用于为已托管在阿里云云解析 DNS（公网权威解析）的域名生成或修改 ROS 模板（`ROSTemplateFormatVersion: 2015-09-01`），核心资源为 `ALIYUN::DNS::DomainRecord`（解析记录）。本页仅覆盖模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。

章节导航：[资源关系](#资源关系) · [常用字段与条件约束](#常用字段与条件约束) · [参数与控制台元数据](#参数与控制台元数据) · [引用与命名规则](#引用与命名规则) · [模板编写与修改规则](#模板编写与修改规则) · [生效前提与校验边界](#生效前提与校验边界) · [查询顺序与工具使用](#查询顺序与工具使用) · [官方来源](#官方来源)

## 资源关系

- 域名已托管时，托管域名作为外部输入通过 `Parameters`（`Type: String`）传入，记录资源的 `Properties.DomainName` 用 `Ref` 引用该参数；添加解析记录无需重复创建托管域、注册域名或购买 DNS 套餐，不要为此在模板中追加托管域资源。
- 一条 `ALIYUN::DNS::DomainRecord` 逻辑资源对应一条解析记录；需要多条记录时声明多个逻辑资源，并分别绑定各自的输出。
- 仅当域名尚未托管时才需要新增托管域资源（如 `ALIYUN::DNS::Domain`），并先完成域名托管与权威 NS 委派等前置步骤；该类资源的属性不在本页覆盖范围，使用前查询目标官方 ROS Schema。
- 记录依附于已托管域名：`DomainName` 确定域名，`RR` 确定相对主机记录，二者共同构成完整解析域名。

## 常用字段与条件约束

以下属性均为 `Resources.<逻辑ID>.Properties` 的直接字段，完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`，无嵌套配置对象或列表项；不要凭字段名或 API/SDK 参数名推断 ROS 层级。

| 属性路径 | 类型 | 必填 | 说明与约束 |
| --- | --- | --- | --- |
| `Properties.DomainName` | String | 是 | 已托管的域名；通常用 `Ref` 引用域名输入参数 |
| `Properties.RR` | String | 是 | 相对于 `DomainName` 的主机记录；根域使用 `@` |
| `Properties.Type` | String | 是 | 记录类型，如 `CNAME`、`TXT` 等，决定 `Value` 的格式；完整枚举以官方 ROS Schema 为准 |
| `Properties.Value` | String | 是 | 该类型所需的一个字符串值 |
| `Properties.TTL` | Integer | 否 | 整数秒；允许范围受 DNS 套餐限制，具体范围本页未确认，需要时查询官方文档；用户明确指定时按指定值写入 |
| `Properties.Line` | String | 否 | 解析线路；可显式取 `default`（默认线路）；完整枚举以官方 ROS Schema 为准 |

按类型的条件约束：

- `CNAME`：`Value` 必须是目标域名，不能是带协议或路径的 URL；避免与同名（同 `RR`）其他类型记录冲突。
- `TXT`：`Value` 为业务提供的文本，原样保留等号、空格等实际字符，不做改写、转义、增删或包裹。
- `TTL` 与 `Line` 仅在用户要求或场景需要时显式设置，不主动补齐默认值。
- 必填/可选状态、取值范围与其他类型专用属性未在本页覆盖的，以目标官方 ROS Schema 为准；无法确认时在交付说明中注明，不要猜测。

## 参数与控制台元数据

- 外部输入（托管域名、记录目标等）通过 `Parameters` 声明，资源属性用 `Ref` 引用。
- `Parameters.<参数名>.AssociationProperty` 是控制台关联属性，不是资源属性，不得写入 `Properties`：表示托管域名的参数可用 `ALIYUN::DNS::Domain::ValidateDomain`（便于在控制台选择并校验已托管域名），普通字符串参数用 `String`。AssociationProperty、Label 与参数分组的统一设置要求见 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)，按该规范为参数配置；控制台元数据不适用资源 Properties 的“不主动补齐可选默认值”限制，该限制仅针对资源属性（如 `TTL`、`Line`）。
- 参数的 `Type`、`Default`、`AllowedValues` 等按用户要求设置，不擅自添加或删改。

## 引用与命名规则

- 用户明确指定的资源逻辑 ID 必须逐字保留：`Ref` 与 `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
- `Ref` 的合法目标：已声明的资源、已声明的参数、支持的 ROS 伪参数。
- `Fn::GetAtt` 只能获取已声明资源的合法属性；不能把参数或伪参数作为被取属性的资源。两条规则的合法目标集合不同，不得合并混用。
- `ALIYUN::DNS::DomainRecord` 可引用的输出为 `RecordId`（记录 ID），经 `Fn::GetAtt` 获取，用于核对所创建的记录，不能用输入域名或 `RR` 替代；其他可取属性未覆盖时查询官方 Schema。

输出绑定最短示例（占位符）：

```json
{ "Fn::GetAtt": [ "<记录资源逻辑ID>", "RecordId" ] }
```

## 模板编写与修改规则

- 仅补充用户要求、必填或条件必填的属性；不主动补齐可选默认值（如用户未要求时不额外写 `TTL`、`Line`）。可选能力可按需启用，启用条件见字段表。
- 修改已有模板时，保持其他记录的 `RR`、`Type`、`Value`、`TTL`、`Line` 与输出绑定不变，只改动目标记录。
- 本页的资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源；用户指定的命名及未授权改动部分必须保留。
- 最短局部示例（占位符，非完整模板）：

```json
{
  "<逻辑ID>": {
    "Type": "ALIYUN::DNS::DomainRecord",
    "Properties": {
      "DomainName": { "Ref": "<域名参数>" },
      "RR": "<主机记录，根域为 @>",
      "Type": "<记录类型>",
      "Value": "<记录值或参数引用>"
    }
  }
}
```

## 生效前提与校验边界

- 解析实际生效依赖：域名所有权、权威 NS 委派、无同名记录冲突、套餐允许的 TTL；模板本身不能证明解析已传播生效，创建后可用 `RecordId` 输出核对记录。
- 离线校验要点：JSON 合法；`ROSTemplateFormatVersion` 为 `2015-09-01`；必填属性齐全；`Ref` / `Fn::GetAtt` 目标均已声明且符合上文各自的合法目标规则；记录类型与记录值匹配；记录输出绑定到对应记录资源的 `RecordId`；用户指定的逻辑 ID 逐字保留。
- 模板生成与离线校验通过，不代表资源库存、权限、部署或运行时健康已验证，不据此宣称部署成功。

## 查询顺序与工具使用

1. 先读本页；模板结构、常用函数与输出规范见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数元数据规范见 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
2. 本页未覆盖的字段或版本差异查询目标官方 ROS Schema（见官方来源）。
3. 仍无法确认的字段，在交付中明确说明，不要凭字段名或 API/SDK 参数推断。
4. 使用环境实际提供的文件读取、列表与搜索工具；工具调用返回 `Unknown tool` 时，改用可用的列表/读取工具重试，不要反复调用不存在的工具名。

## 官方来源

- `ALIYUN::DNS::DomainRecord` ROS 资源文档（随离线官方知识提供，URL 仅记录来源出处）：https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-dns-domainrecord
- 本页字段约束以上述官方文档与官方 ROS Schema 为准；未覆盖内容使用前查询官方 Schema。