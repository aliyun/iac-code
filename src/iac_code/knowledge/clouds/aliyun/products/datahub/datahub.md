# 阿里云流数据处理平台 DataHub ROS 资源参考

本页路径：`knowledge://clouds/aliyun/products/datahub/datahub.md`。适用于在阿里云 ROS 原生模板（`ROSTemplateFormatVersion: "2015-09-01"`）中生成、解释与离线校验 DataHub 资源，覆盖 `ALIYUN::DATAHUB::Project` 与 `ALIYUN::DATAHUB::Topic`，不表示 DataHub 仅有这两类资源。字段约束依据官方资源文档与 ROS `GetResourceType` 属性摘要（来源见文末）。本页仅支撑模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。

## 导航与查询顺序

1. 生成模板前先读共享 Wiki [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（ROS 原生模板最佳实践与常用函数）；参数规范（AssociationProperty、Label、分组）见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品归属不明时查 [产品导航 index.md](knowledge://clouds/aliyun/products/index.md)。
2. 本页未覆盖、存疑或有版本差异的字段：调用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<完整资源类型>"})` 查目标资源官方 schema；文档检索用 `aliyun_doc_search`（ROS 传 `category_id=28850`）。无法确认时如实说明，不得凭字段名或 API/SDK 参数推断 ROS 层级，也不得猜测取值。
3. 瞬时失败重试：API 元数据暂时不可用、DNS 解析失败等属瞬时错误，短暂等待后原样重试同一调用一次；仍失败则报告为瞬时失败，退回本页已核实约束与任务明确给定的取值继续编写并标注未核实项，不得据此判定该 API 不受支持或资源类型不存在，也不得以未经核实的记忆值替代官方约束。

## 资源关系与依赖

- `ALIYUN::DATAHUB::Project`：DataHub 项目，顶层容器资源，可独立创建，是 Topic 的上级容器。
- `ALIYUN::DATAHUB::Topic`：数据主题，必须归属于某个 Project，通过 `Properties.ProjectName` 指定所属项目名称；取值必须与目标 Project 的 `ProjectName` 一致，并满足同一命名约束（长度 3–32、以字母开头、仅字母/数字/下划线 `_`）。
- 所属 Project 既可以在同一模板中创建（Topic 引用其输出属性建立依赖），也可以是已存在的项目（名称由参数或字面量传入）；不得把“必须同模板创建 Project”当作产品全局限制。
- 同模板先建 Project、再在其下建 Topic：Topic 的 `Properties.ProjectName` 用 `{"Fn::GetAtt": ["<Project逻辑ID>", "ProjectName"]}` 引用 Project 的合法输出属性，引用即自动建立隐式依赖，ROS 先创建被引用资源；无属性引用但仍需保证顺序时，在 Topic 资源上用 `"DependsOn": "<Project逻辑ID>"` 显式声明。
- 资源与输出可挂 `Condition` 实现按条件创建，条件常用 `Fn::Equals` 等函数定义（用法见 ros-template.md）。

## ALIYUN::DATAHUB::Project 字段与输出

属性（均位于该资源的 `Properties` 下）：

| 属性路径 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| Properties.Comment | string | 必填 | 项目描述；长度上限 1024 |
| Properties.ProjectName | string | 必填 | 项目名称；长度 3–32；以字母开头，仅允许字母、数字、下划线（_） |

输出属性（`Fn::GetAtt` 可取）：`ProjectName`。

## ALIYUN::DATAHUB::Topic 字段、条件约束与输出

属性（均位于该资源的 `Properties` 下）：

| 属性路径 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| Properties.Comment | string | 必填 | 主题描述；官方摘要未列出附加约束 |
| Properties.ProjectName | string | 必填 | 所属项目名称；长度 3–32；以字母开头，仅允许字母、数字、下划线（_）；须与所属 Project 的项目名一致 |
| Properties.RecordType | string | 必填 | 枚举 `TUPLE`（结构化数据）、`BLOB`（非结构化数据） |
| Properties.TopicName | string | 必填 | 主题名称；长度 3–64；以字母开头，仅允许字母、数字、下划线（_） |
| Properties.Lifecycle | integer | 可选 | 数据存储生命周期；最小值 1；仅在用户要求或业务需要时写入 |
| Properties.RecordSchema | string | 条件必填 | `RecordType=TUPLE` 时必须指定 schema；`RecordType=BLOB` 时不传该参数 |
| Properties.ShardCount | integer | 可选 | 初始 shard 数；最小值 1；仅在用户要求或业务需要时写入 |

输出属性（`Fn::GetAtt` 可取）：`ProjectName`、`TopicName`。

`RecordSchema` 在 ROS 中是 string 属性而非嵌套对象；其内容格式未被本摘要覆盖，需要时查询官方文档或 `GetResourceType` 确认后再写入。

## 典型场景：先创建 Project，再在其下创建 Topic

最短局部示例（占位符代替实际逻辑 ID 与取值，非完整模板答案；Topic 通过 `Fn::GetAtt` 引用 Project 的 `ProjectName` 输出，同时建立对 Project 的依赖，无需再写 `DependsOn`）：

```json
{
  "Resources": {
    "<Project逻辑ID>": {
      "Type": "ALIYUN::DATAHUB::Project",
      "Properties": {
        "ProjectName": "<3-32位、字母开头的项目名>",
        "Comment": "<项目描述>"
      }
    },
    "<Topic逻辑ID>": {
      "Type": "ALIYUN::DATAHUB::Topic",
      "Properties": {
        "ProjectName": {"Fn::GetAtt": ["<Project逻辑ID>", "ProjectName"]},
        "TopicName": "<3-64位、字母开头的主题名>",
        "RecordType": "BLOB",
        "Comment": "<主题描述>"
      }
    }
  },
  "Outputs": {
    "<输出逻辑ID>": {
      "Label": "<输出显示名>",
      "Value": {"Fn::GetAtt": ["<Topic逻辑ID>", "TopicName"]}
    }
  }
}
```

- 上例 `RecordType` 为 `BLOB`，故不传 `RecordSchema`；改用 `TUPLE` 时必须补充 `RecordSchema`。
- 项目已存在或名称由调用方提供时，`ProjectName` 可直接引用 String 参数（`{"Ref": "<参数名>"}`）或传符合约束的名称字面量，模板中无需声明 Project 资源。
- 输出取值只能使用已核实的可用输出属性：Project 可取 `ProjectName`，Topic 可取 `ProjectName`、`TopicName`；按共享 Wiki 要求，输出须定义 `Label`（应用访问链接用 `Console.` 前缀，见 ros-template.md）。
- 资源受 `Condition` 控制且输出引用该资源时，输出须声明相同 `Condition`，避免引用未创建的资源。

## 引用与命名规则

- `Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 只能获取已声明资源的合法输出属性（形如 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`，本页两种资源的可用输出见上），不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，不得合并或混用。
- `Ref` 引用具体资源时的返回值未被本页证据覆盖，需要时查 `GetResourceType` 或官方文档确认；跨资源取属性优先使用本页已列出的 `Fn::GetAtt` 输出。
- 用户明确指定的资源逻辑 ID、参数名与输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页占位符仅示意结构，不得覆盖用户命名。
- 任务指定了 `Ref`、`Fn::GetAtt` 或特定引用目标时逐项核对，即使存在其他有效写法，也按任务约束输出。用户以文字指定的资源模式、版本或规格须落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 名称与枚举约束作用于属性最终取值：无论来自字面量还是参数引用，`ProjectName`/`TopicName` 都须满足上述长度与字符规则，`RecordType` 取值须在枚举内；可在参数层用 `AllowedValues` 收敛枚举。
- 名称类属性经参数传入时，建议参数约束与属性 schema 约束一致（如 `ProjectName` 长度 3–32、`TopicName` 长度 3–64、Project 的 `Comment` 不超过 1024，可用 `MinLength`/`MaxLength`/`AllowedPattern` 表达），避免校验失败。
- `Comment` 长度上限须按资源区分：1024 仅适用于 `ALIYUN::DATAHUB::Project` 的 `Comment`；`ALIYUN::DATAHUB::Topic` 的 `Comment` 官方摘要未给出长度约束，不得把 1024 上限套用到 Topic 的描述属性或其传入参数。
- 参数 `AssociationProperty` 须使用已确认取值（高频参考表见 template-parameters.md）；DataHub 名称/描述类自由文本参数在已确认表中无对应项，不得臆造取值，需要时按该页指引用 `aliyun_doc_search` 查询官方文档。共享规范虽要求所有参数添加 `AssociationProperty`，但无已确认取值且检索无法确认时，按本页约束省略该字段并在交付说明中如实注明，不得为满足通用规范臆造取值。

## 模板生成与离线校验

- 仅补充用户要求、必填或条件必填的属性，不主动为可选属性（如 `Lifecycle`、`ShardCount`）补齐默认值；可选能力按需启用并满足其约束。用户指定的命名及未授权改动的部分必须保留。
- 每个资源显式写出 `Properties`；必填属性不得省略。任务对资源或输出范围的限制属于任务约束，不得推广为产品全局限制；本页资源类型约束只适用于涉及的资源，不据此删除模板中既有的非目标资源。
- 离线校验清单：
  - 模板为合法 JSON（写入模板文件后可用 Python `json` 模块加载验证），含 `ROSTemplateFormatVersion`、`Resources` 及所需的 `Parameters`/`Outputs`/`Conditions`；资源 `Type` 拼写正确。
  - 必填齐全：Project 的 `Comment`、`ProjectName`；Topic 的 `Comment`、`ProjectName`、`RecordType`、`TopicName`。
  - 命名与范围：`ProjectName` 长度 3–32、`TopicName` 长度 3–64，均以字母开头、仅字母/数字/`_`；Project 的 `Comment` 不超过 1024；提供 `Lifecycle`、`ShardCount` 时须为不小于 1 的整数。
  - `RecordType` 仅限 `TUPLE`/`BLOB`；`RecordSchema` 的有无与 `RecordType` 匹配（`TUPLE` 必带、`BLOB` 不传）。
  - 逐引用核对：逻辑 ID 唯一；`Ref` 目标为已声明资源、参数或支持的伪参数；`Fn::GetAtt` 目标为已声明资源且属性名在该资源可用输出列表内；条件资源与引用它的输出条件一致。
  - 输出已定义 `Label`；用户指定的逻辑 ID、参数名与引用表达式逐字一致；未主动添加可选默认值。
  - 仅使用本页或官方 schema 确认的资源类型与属性；未确认字段明确说明，不引入未核实的参数值、产品范围或部署能力。
- 以上均为模板结构与离线校验，不等同于云端部署验证，不宣称云端创建结果。

## 官方来源

- ALIYUN::DATAHUB::Project：https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123
- ALIYUN::DATAHUB::Topic：https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123

本页字段约束取自上述官方文档的离线属性摘要（含 `GetResourceType` 约束）；共享 Wiki 页面为内部导航与最佳实践，链接见「导航与查询顺序」。
