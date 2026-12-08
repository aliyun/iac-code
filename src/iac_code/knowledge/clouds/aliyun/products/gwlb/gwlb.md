# 网关型负载均衡 GWLB ROS 产品参考

本页地址：`knowledge://clouds/aliyun/products/gwlb/gwlb.md`。

## 适用范围与导航

- 适用于阿里云网关型负载均衡 GWLB 的原生 ROS JSON 模板（`ROSTemplateFormatVersion` 为 `"2015-09-01"`）生成与离线校验，覆盖 `ALIYUN::GWLB::ServerGroup` 与 `ALIYUN::GWLB::Listener` 两类资源的模板写法、属性约束、依赖关系与输出。
- 本页仅支撑模板生成与离线校验结论，不代表已验证云端库存、权限、部署结果或运行时健康。
- 字段摘要依据官方 ROS 资源文档的离线摘录整理（出处见文末）。摘录未覆盖的子字段、被截断的字符集与枚举释义、版本或地域差异，使用前查询目标官方 schema（`ROS/GetResourceType` 或对应官方文档页）确认；无法确认时明确说明，不得凭字段名或 API/SDK 参数推断 ROS 层级与取值。
- 章节导航：资源关系与依赖 → ServerGroup 属性与输出 → Listener 属性与输出 → 通用引用与命名规则 → 典型场景与条件化创建 → 易错点与必要校验 → 官方 schema 查询与瞬时失败重试 → 官方来源。
- 相关 Wiki 页面（绝对 `knowledge://` 地址）：ROS 原生模板通用最佳实践（常用函数、条件部署、嵌套栈等）见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，生成 ROS 模板前必读；模板参数规范与 `AssociationProperty` / `AssociationPropertyMetadata` 元数据见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品知识总导航见 [index.md](knowledge://clouds/aliyun/products/index.md)。查询顺序：GWLB 产品字段与约束以本页为准，通用模板结构、函数与参数规范以上述 ROS 专题页为准。

## 资源关系与依赖

| 资源类型 | 用途 | 必填属性（Properties 下） |
| --- | --- | --- |
| `ALIYUN::GWLB::ServerGroup` | 后端服务器组，归属于某个 VPC | `VpcId` |
| `ALIYUN::GWLB::Listener` | 监听器，绑定 GWLB 实例与服务器组 | `LoadBalancerId`、`ServerGroupId` |

- 监听器依赖服务器组：`Properties.ServerGroupId` 填服务器组 ID。同模板创建时，推荐用 `{"Fn::GetAtt": ["<服务器组逻辑ID>", "ServerGroupId"]}` 引用已声明的服务器组资源（`ServerGroupId` 是官方已核实的输出属性）；使用已有服务器组时，声明 String 参数并以 `Ref` 承接。`Ref` 对 `ALIYUN::GWLB::ServerGroup` 资源的返回值未在离线摘录中确认，以官方资源文档说明为准，不得凭推断填写。
- 监听器依赖 GWLB 实例：`Properties.LoadBalancerId` 填网关型负载均衡实例 ID。离线材料未包含 GWLB 实例本身的 ROS 资源类型，由参数传入已有实例 ID；如需在模板内声明实例资源，先查官方 ROS 资源目录确认类型与字段，未确认前不得虚构。
- 服务器组依赖 VPC：`Properties.VpcId` 填 VPC 实例 ID；`ServerGroupType` 为 `Instance` 时，仅该 VPC 内的服务器可加入服务器组。
- 通过 `Ref` / `Fn::GetAtt` 建立的引用会让 ROS 自动处理创建顺序（先服务器组、后监听器）；不要对参数或伪参数取属性来表达依赖。
- 资源与输出（`Outputs`）均支持绑定 `Condition`；仅在特定条件下创建资源时，其对应输出应绑定同一条件，避免输出引用未创建的资源。

## ALIYUN::GWLB::ServerGroup 属性与输出

属性均位于资源的 `Properties` 下，表中为完整属性路径。`ConnectionDrainConfig`、`HealthCheckConfig` 是 `Properties` 下的配置对象（map），`Servers`、`Tags` 是列表（list），子字段属于各自对象/列表项层级，不要与顶层属性混淆：

| 属性路径 | 类型 | 必填 | 约束与默认值 |
| --- | --- | --- | --- |
| `Properties.VpcId` | string | 必填 | VPC 实例 ID；`ServerGroupType=Instance` 时仅可添加该 VPC 内的服务器 |
| `Properties.Protocol` | string | 可选 | 后端协议，仅允许 `GENEVE`（默认 `GENEVE`，`AllowedValues = ["GENEVE"]`） |
| `Properties.Scheduler` | string | 可选 | 调度算法，`AllowedValues = ["5TCH", "3TCH", "2TCH"]`，默认 `5TCH`（五元组一致性哈希）；`3TCH`、`2TCH` 的官方释义在摘录中被截断，使用前查官方文档 |
| `Properties.ServerGroupType` | string | 可选 | `AllowedValues = ["Instance", "Ip"]`，默认 `Instance`（实例类型，可添加 Ecs、Eni、Eci 实例）；`Ip` 类型的说明在摘录中被截断，使用前核对官方文档 |
| `Properties.ServerGroupName` | string | 可选 | 长度 2~128 字符，须以大写字母或中文开头，可包含数字；完整允许字符集在摘录中被截断，以官方文档为准 |
| `Properties.ResourceGroupId` | string | 可选 | 资源组 ID |
| `Properties.ConnectionDrainConfig` | map | 可选 | 连接优雅中断配置对象；子字段未在摘录中给出，启用前查询官方 schema，子字段路径形如 `Properties.ConnectionDrainConfig.<子字段>` |
| `Properties.HealthCheckConfig` | map | 可选 | 健康检查配置对象；子字段未在摘录中给出，启用前查询官方 schema，子字段路径形如 `Properties.HealthCheckConfig.<子字段>` |
| `Properties.Servers` | list | 可选 | 后端服务器列表；列表项结构未在摘录中给出，填写前查询官方 schema；`Instance` 类型受 `VpcId` 所指 VPC 范围约束 |
| `Properties.Tags` | list | 可选 | 标签，最多 20 项（`Length.Max = 20`）；列表项结构以官方文档为准 |

`Fn::GetAtt` 可用输出属性：`ConnectionDrainConfig`、`CreateTime`、`HealthCheckConfig`、`Protocol`、`ResourceGroupId`、`Scheduler`、`ServerGroupId`、`ServerGroupName`、`ServerGroupType`、`Servers`、`Tags`、`VpcId`。取服务器组 ID 用 `ServerGroupId`。

上述 map 配置对象与 list 列表项的子字段，不得凭字段名或 API/SDK 参数推断 ROS 嵌套层级，一律以 `GetResourceType` 返回的 schema 或官方文档页为准。

## ALIYUN::GWLB::Listener 属性与输出

属性均位于资源的 `Properties` 下，表中为完整属性路径：

| 属性路径 | 类型 | 必填 | 约束与默认值 |
| --- | --- | --- | --- |
| `Properties.LoadBalancerId` | string | 必填 | GWLB 实例 ID |
| `Properties.ServerGroupId` | string | 必填 | 服务器组 ID，可引用同模板声明的 `ALIYUN::GWLB::ServerGroup` |
| `Properties.ListenerDescription` | string | 可选 | 长度 2~256 字符，支持中英文字母，可包含数字；完整允许字符集在摘录中被截断，以官方文档为准 |
| `Properties.Tags` | list | 可选 | 标签，最多 20 项（`Length.Max = 20`）；列表项结构以官方文档为准 |

`Fn::GetAtt` 可用输出属性：`ListenerDescription`、`ListenerId`、`LoadBalancerId`、`ServerGroupId`、`Tags`。取监听器 ID 用 `ListenerId`。

- 离线摘录中该资源没有端口、协议等监听字段；不要从其他负载均衡产品的 Listener 字段推断 GWLB Listener 的属性或层级。
- `Listener` 没有 `VpcId` 属性，也没有 `VpcId`、`CreateTime`、`Scheduler` 等输出；不得把 `ServerGroup` 的属性或输出清单套用到 `Listener`。

## 通用引用与命名规则

- 用户明确指定的资源逻辑 ID 必须逐字保留：`Ref`、`Fn::GetAtt` 及条件、输出中都必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的 `<...>` 占位符仅示意结构，实际模板以用户指定命名为准。
- `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数（具体清单以 ROS 官方文档为准）。
- `Fn::GetAtt` 只能获取已声明资源的合法属性，形如 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`，且属性名须在该资源官方输出属性清单内；不能把参数或伪参数作为被取属性的资源。
- 两个运算符的合法目标集合不同，不得混为一谈：`Ref` 可指向参数/伪参数；`Fn::GetAtt` 的第一个元素只能是已声明资源的逻辑 ID。
- 用户明确指定引用表达式及其目标时，以指定写法为准，交付前逐项核对，即使本页示例使用另一种有效写法。
- 由调用方提供的 ID 应声明为参数并以 `Ref` 承接，不在模板中写死具体实例 ID。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `Protocol`、`Scheduler`、`ServerGroupType` 的默认值无须显式写入）；用户明确要求写入的取值即使等于服务默认值，也必须显式写入对应属性。常用可选能力（健康检查 `HealthCheckConfig`、连接优雅中断 `ConnectionDrainConfig`、调度算法 `Scheduler`、后端服务器 `Servers`、标签 `Tags`）按需启用，启用前先按官方文档确认其子字段结构并遵守其约束。
- 参数元数据 `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内（不是资源 `Properties`），只按用户明确指定的字段和值填写，未指定时不主动添加；详细规范见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 条件化创建：在 `Conditions` 中定义 `Fn::Equals`，常见写法为参数引用（`{"Ref": "<参数名>"}`）与对应字面值比较；条件名、参数名、`AllowedValues` 的取值与顺序及操作数顺序以用户指定为准。在资源与输出上通过 `Condition` 字段挂接；引用了条件化资源的输出应挂接相同条件，避免资源未创建时输出引用失败。
- 任务给出的资源类型或数量限制只适用于该任务涉及的资源，不据此删除模板中既有的其他非目标资源；用户未授权改动的部分必须原样保留；场景性选择不得推广为产品的全局限制。
- 任务必需但本页未确认的字段，查询目标官方 schema；无法确认时在交付说明中如实写明，不得填入猜测值。

## 典型场景：同一模板创建服务器组与监听器

最短局部骨架（占位符示意结构，非完整模板答案；省略可选属性，按需补充；逻辑 ID 与参数名以用户指定为准，逐字使用）：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<VPC参数名>": {"Type": "String"},
    "<GWLB实例ID参数名>": {"Type": "String"}
  },
  "Resources": {
    "<服务器组逻辑ID>": {
      "Type": "ALIYUN::GWLB::ServerGroup",
      "Properties": {
        "VpcId": {"Ref": "<VPC参数名>"}
      }
    },
    "<监听器逻辑ID>": {
      "Type": "ALIYUN::GWLB::Listener",
      "Properties": {
        "LoadBalancerId": {"Ref": "<GWLB实例ID参数名>"},
        "ServerGroupId": {"Fn::GetAtt": ["<服务器组逻辑ID>", "ServerGroupId"]}
      }
    }
  }
}
```

- 监听器通过 `Fn::GetAtt` 引用服务器组输出，ROS 据此先创建服务器组再创建监听器；若引用已存在的服务器组，将 `ServerGroupId` 改为 `Ref` 对应 String 参数即可。
- 需要输出资源 ID 时，在 `Outputs` 中使用已核实属性，如 `{"Fn::GetAtt": ["<服务器组逻辑ID>", "ServerGroupId"]}`、`{"Fn::GetAtt": ["<监听器逻辑ID>", "ListenerId"]}`。
- 资源绑定 `Condition` 时，其输出也应绑定同一条件，局部示例：

```json
{
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": {"Fn::GetAtt": ["<服务器组逻辑ID>", "ServerGroupId"]}
    }
  }
}
```

- 每个资源显式写出 `Properties`；仅声明用户要求的资源与输出。

## 易错点与必要校验

- 必填遗漏：服务器组缺 `VpcId`，或监听器缺 `LoadBalancerId` / `ServerGroupId`；`ServerGroupId` 只能指向服务器组（资源引用或参数提供的 ID），不得填 GWLB 实例 ID 或 VPC ID。
- 枚举写错：`Protocol` 仅 `GENEVE`；`Scheduler` 仅 `5TCH` / `3TCH` / `2TCH`；`ServerGroupType` 仅 `Instance` / `Ip`。不要套用其他负载均衡产品的协议或调度取值。
- 输出清单混淆：两类资源的可用输出属性不同，不得把 `ServerGroup` 的输出清单套用到 `Listener`，也不得为 `Listener` 填写 `VpcId` 属性。
- 长度/数量超限：`ServerGroupName` 2~128 字符且首字符为大写字母或中文；`ListenerDescription` 2~256 字符；两类资源 `Tags` 均最多 20 项。
- 条件约束复核：`ServerGroupType=Instance` 时，`Servers` 不得超出 `VpcId` 所指 VPC 的范围。
- 引用错误：`Fn::GetAtt` 属性不在官方输出清单、第一元素指向参数或伪参数，或改写了用户指定的逻辑 ID。
- 层级错误：把 map/list 的子字段平铺到 `Properties`，或凭 API/SDK 参数推断 ROS 嵌套。
- 条件失配：引用条件化资源的输出未挂接同一 `Condition`。
- 交付前离线校验：JSON 可解析；`ROSTemplateFormatVersion` 为 `"2015-09-01"`；资源 `Type` 正确；每个资源显式写出 `Properties`；必填项齐全（Listener 的两个 ID、ServerGroup 的 `VpcId`）；枚举、长度与列表上限满足；`Ref` 目标均已声明或为合法伪参数；`Fn::GetAtt` 的资源已声明且属性在其输出清单内；用户指定的逻辑 ID、参数名、`Ref` / `Fn::GetAtt` 表达式、条件与输出的挂接逐项逐字核对未被改动；未添加用户未要求的可选属性。

## 官方 schema 查询与瞬时失败重试

- 需要确认未覆盖字段（如 `HealthCheckConfig`、`ConnectionDrainConfig` 的子字段，`Servers`、`Tags` 的列表项结构）、`Ref` 返回值、被截断的字符集与枚举释义或版本差异时，查询官方 ROS 资源文档页，或用 API 工具调 `ROS/GetResourceType`，如 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::GWLB::ServerGroup"})`；工具名以当前会话可用工具清单为准（技能文档写作 `aliyun_api`，部分运行时对外暴露为 `aliyun_api_doc`）。文档搜索用 `aliyun_doc_search`（ROS 传 category_id=28850），摘要不够再用 `web_fetch` 获取完整文档。
- `ROS/GetResourceType` 元数据返回“暂时不可用（temporarily unavailable）”属临时故障：短暂等待后对同一调用原样重试一次；仍失败则如实报告临时故障，不要把该 API 当作不支持，也不要改用猜测值或凭记忆补造字段。
- 文档搜索出现网络/DNS 解析失败时同样先重试；持续失败可回退到本页已核实的离线官方知识，并注明未确认部分。

## 官方来源

- `ALIYUN::GWLB::Listener`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-gwlb-listener
- `ALIYUN::GWLB::ServerGroup`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-gwlb-servergroup

以上 URL 为字段约束的官方出处；本页依据其离线摘录整理，摘录截断处均已标注“以官方文档为准/使用前查询官方 schema”。
