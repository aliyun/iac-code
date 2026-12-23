# 配置与排查 PAI-DSW 实例标签

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

当企业统一标签规范需要落到 `ALIYUN::PaiDswApi::Instance` 的 `Properties.Labels`，或引入标签后模板校验、创建失败时，先逐项核对键值。`Labels` 可选，用于标注团队、环境、项目、成本中心等业务属性，不能替代 `EcsSpec`、`ImageUrl`、`InstanceName`；实例创建整体判断见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。

适用范围仅限该创建资源的 `Properties.Labels`。条件来自 DSW 实例官方资源页，不是通用云标签规则，也不能套到 `DATASOURCE::PaiDswApi::Instance` 的 `Labels` 输出；数据源只读返回标签，不承担创建时打标签的职责。

## 创建前逐项核对

写入前，对每个列表项核对以下条件（[ALIYUN::PaiDswApi::Instance 官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)）：

- **结构**：`Labels` 是列表，列表项字段为 `Properties.Labels[*].Key` 与 `Properties.Labels[*].Value`；不要写成 Map、普通字符串或逗号拼接文本，也不要把整段企业标签说明直接放入 `Labels`。
- **长度**：`Key` 为 1–128 个字符且不能为空；`Value` 为 0–128 个字符。按实际字符串字符数核对，不按字节估算；空值满足本资源长度条件，是否必须非空由企业规范决定。
- **前缀**：`Key` 与 `Value` 均不能以 `aliyun` 或 `acs:` 开头。注意 `aliyun` 不带冒号，`acs:` 带冒号。
- **URL 内容**：`Key` 与 `Value` 均不能包含 `http://` 或 `https://`，即使出现在中间，即使是文档、需求单、负责人主页或运行手册链接。
- **逐项覆盖**：检查每个标签项的键和值，不能只查第一项、只查键或只查值；任何一个违规项都会使这组标签配置不满足约束，合规项可保留并逐项改写。
- **追到实际取值**：标签经参数、拼接、`Ref` 或外部清单传入时，先还原最终字符串再核对；不要只看参数名或逻辑 ID，并确认绑定的是标签来源而不是业务开关或其他字段。同时核对企业标签字典中的历史值，避免复制说明文字、链接或超长备注。

官方资源页将 `Labels` 标记为不可更新，标签取值应在创建前确定；更新已有栈时不要假定修改模板标签会更新已有实例标签。后续如需变更已创建实例标签，先核对官方资源定义或 PAI 官方操作路径，本页不推断栈外修改方式。

## 常见企业标签写法对照

以下写法是常见示例，不是完整枚举或校验白名单：

| 常见写法 | 对照结果 | 原因与改写方向 |
| --- | --- | --- |
| `team` = `data-platform` | 通过已核对条件 | 长度满足，无禁用前缀或 URL 子串。 |
| `env` = `prod` | 通过已核对条件 | 长度满足，无禁用前缀或 URL 子串。 |
| `cost_center` = `123456` | 通过已核对条件 | 数字值仍按字符串核对长度。 |
| `team` = `""` | 通过本资源长度条件 | 是否留空由企业标签规范决定。 |
| `aliyun-team` = `dev` | 键违规 | 键以 `aliyun` 开头，改为 `cloud-team`、`platform` 等业务键。 |
| `acs:project` = `ml` | 键违规 | 键以 `acs:` 开头，移除前缀改为 `project` 等中性键名。 |
| `owner` = `acs:ml-team` | 值违规 | 值以 `acs:` 开头，改为 `ml-team` 等普通团队标识。 |
| `platform` = `aliyun` | 值违规 | 值以 `aliyun` 开头，改为不以禁用前缀开头的短业务值。 |
| `doc` = `https://help.aliyun.com/zh/pai/` | 值违规 | 值包含 `https://`，改为 `pai-guide` 等短标识，链接放入部署说明或企业文档。 |
| `runbook` = `http://runbook.example` | 值违规 | 值包含 `http://`，改为 `runbook-ml-001` 等稳定短标识，地址另行管理。 |
| `Key` 为空、键或值超过 128 个字符 | 长度违规 | 补业务键名或缩短标识，保留可识别含义，不要机械截断。 |

官方摘录未说明前缀匹配的大小写规则，不要用 `Aliyun`、`ACS:` 等变体绕过限制；未核对前保持未知，并以官方资源定义和实际校验结果为准。

## 失败定位与改写

1. 先记录原始报错，确认是否指向 `Labels`、`Key`、`Value` 或嵌套路径；再展开实际传入值，逐项执行创建前核对清单，不要未定位就反复提交相同模板。
2. 按约束分类改写：去掉 `aliyun`、`acs:` 前缀；把 `http://`、`https://` 链接移出标签并用短稳定标识表达业务含义；超长内容改为可识别的短编码，不要截断成含义不明或重复的键名。
3. 标签来自参数、变量或外部清单时，修正源头取值，并复核所有使用该清单的环境；不要只在一个环境的字面量中临时替换。
4. 不要把标签内容迁移到 `EnvironmentVariables`、`InstanceName` 或其他元数据来绕过校验；这些字段语义和约束不同，还可能暴露敏感信息或引入新失败。
5. 修正后回读整组标签并重新校验，不要只修正第一个违规项。
6. 所有标签均满足已列条件但仍失败时，停止把标签当作唯一原因，转查必填字段、取值来源、账号权限与运行时条件，见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)与[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)。

`Labels` 同时出现在创建资源与数据源输出集合中，可用于回读已配置标签，但输出查询不能绕过创建时输入校验；只读查询边界见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。栈外改过标签后本栈更新仍读到旧 `Labels`，先按该专题的刷新判别核对 `RefreshOptions`（缺省 `Never` 不随栈更新重查），不要据此判定标签写入失败或重建实例。
