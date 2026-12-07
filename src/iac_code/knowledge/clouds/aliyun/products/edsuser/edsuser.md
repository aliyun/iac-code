# 无影云桌面便捷账号用户管理（EdsUser）ROS 参考

本页路径：`knowledge://clouds/aliyun/products/edsuser/edsuser.md`

## 导航

- [适用范围](#适用范围)
- [资源关系](#资源关系)
- [常用字段与约束](#常用字段与约束)
- [条件规则与易错点](#条件规则与易错点)
- [模板生成规则](#模板生成规则)
- [条件创建](#条件创建)
- [可引用输出](#可引用输出)
- [引用与命名规则](#引用与命名规则)
- [最小使用场景](#最小使用场景)
- [离线校验要点](#离线校验要点)
- [查询顺序与重试](#查询顺序与重试)
- [官方来源与未确认项](#官方来源与未确认项)

## 适用范围

- 适用于无影云桌面便捷账号用户管理的原生 ROS JSON 模板（`ROSTemplateFormatVersion: "2015-09-01"`）生成、修改与离线校验，目标资源类型为 `ALIYUN::EdsUser::User`。
- 本页仅覆盖模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。
- 字段约束以官方类型定义为准；本页未覆盖或摘要截断的字段，使用前必须查询目标官方 schema 确认，无法确认时在交付说明中注明。

## 资源关系

- `ALIYUN::EdsUser::User` 创建一个无影云桌面便捷账号终端用户，唯一必填属性为 `EndUserId`，可独立声明；离线官方摘要未给出对其他资源的强制依赖。
- `OrgId` 指向用户所属组织，取值应为已有组织 ID，来自用户提供的参数或已声明资源，先确认来源，不得虚构。组织对应的资源类型未包含在离线摘要中；需要在同一模板中创建组织时，先查询官方 ROS 资源目录确认资源类型与属性，不得凭字段名或 API/SDK 参数名推断 ROS 层级。
- 下表字段均为该资源 `Properties` 下的一级属性（完整路径 `Properties.<属性名>`）；离线摘要未确认嵌套配置对象或列表项。如官方 schema 更新出现嵌套结构，须按完整属性路径（资源 → Properties → …）核对，区分 Properties、配置对象与列表项。

## 常用字段与约束

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `EndUserId` | string | 必填 | 终端用户名；3~24 个字符，仅允许小写字母、数字、下划线（`_`） |
| `Email` | string | 可选 | 接收桌面分配等事件通知的邮箱；说明在离线摘要中被截断，其条件必填规则以官方 schema 为准 |
| `Phone` | string | 可选 | 手机号；国际站不支持 |
| `Password` | string | 可选 | 初始密码；留空时向指定邮箱发送密码重置邮件 |
| `PasswordExpireDays` | string | 可选 | 密码有效期 30~365 天，不设置时密码永久有效；注意 ROS 类型为 string 而非整数；到期后行为说明被截断，需要时查询官方 schema |
| `AutoLockTime` | string | 可选 | 账号自动锁定时间，格式 `yyyy-MM-dd HH:mm:ss` |
| `OwnerType` | string | 可选 | 账号归属类型；`AllowedValues`：`["Normal", "CreateFromManager"]`，不得自造枚举值 |
| `IsLocalAdmin` | boolean | 可选 | 是否将该便捷账号设为本地管理员 |
| `OrgId` | string | 可选 | 用户所属组织 ID |
| `RealNickName` | string | 可选 | 用户显示名称 |
| `BusinessChannel` | string | 可选 | 业务渠道 |
| `Remark` | string | 可选 | 备注 |

## 条件规则与易错点

- `Password` 与 `Email` 联动：`Password` 留空时，系统向指定邮箱发送密码重置邮件，该场景应提供有效 `Email`；`Email` 的完整条件必填细节以官方文档为准，不得凭记忆补全截断内容。
- `PasswordExpireDays` 仅在需要设置有效期（30~365 天）时写入，默认永久有效；到期后行为摘要未完整给出，需要时查询官方文档。
- `OwnerType` 仅接受 `Normal`、`CreateFromManager`。
- `EndUserId` 长度 3~24，大写字母或允许字符集之外的字符不合法。
- `Phone` 在国际站不可用，面向国际站的模板不要依赖手机号。
- `AutoLockTime` 必须严格按 `yyyy-MM-dd HH:mm:ss` 格式以字符串传入。

## 模板生成规则

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `IsLocalAdmin`、`PasswordExpireDays`）可以介绍，但仅在用户要求或满足启用条件时写入，并满足其类型、枚举与范围约束。
- 用户明确指定的取值（模式、版本、规格等）必须落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 每个资源显式写出 `Properties`；仅声明用户要求的资源与输出，不新增额外资源或输出。
- 任务要求取值由调用方提供时，通过 `Parameters` 表达，不硬编码业务取值；必填参数以不设置 `Default` 表达；参数定义只填写用户指定或约束校验必需的字段，不主动添加未要求的元数据（如 `AllowedPattern` 等参数侧约束仅在用户要求时添加）。
- `AssociationProperty` / `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写，不虚构。
- 本页资源类型约束仅适用于 `ALIYUN::EdsUser::User`，不得据此删除或改写模板中既有非目标资源。
- 任务必需但未确认的字段：查询目标官方 schema；仍无法确认时明确说明，不猜测。

## 条件创建

按环境开关控制资源创建的通用写法（`Conditions`）：声明 String 参数并按用户要求设置 `AllowedValues`（顺序与取值逐字保留）；在 `Conditions` 中用 `Fn::Equals` 比较 `{"Ref": "<参数名>"}` 与对应枚举值；资源与输出通过 `Condition` 键关联条件。局部示例（占位符，非完整模板）：

```json
{
  "Conditions": {
    "<条件名>": { "Fn::Equals": [ { "Ref": "<参数名>" }, "<枚举值>" ] }
  }
}
```

资源或输出中写 `"Condition": "<条件名>"`。条件不满足时资源不创建，引用该资源属性的输出项应挂同一条件，避免引用不存在的资源。场景选择不能推广为产品的全局限制。

## 可引用输出

- 离线摘要确认的可用输出属性仅 `EndUserId`，通过 `{"Fn::GetAtt": ["<资源逻辑ID>", "EndUserId"]}` 获取。
- 其他输出属性未列入摘要；需要时查询官方 schema 确认，不得凭属性名推断输出存在。

## 引用与命名规则

- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。修改既有模板时，保留用户指定的命名及未授权改动的部分。
- `Ref` 的合法目标：已声明资源、已声明参数、支持的 ROS 伪参数（具体清单以官方文档为准）。
- `Fn::GetAtt` 只能获取已声明资源的合法属性；参数与伪参数不能作为被取属性的目标。
- 两个运算符的合法目标集合不同，必须分别核对，不得合并为同一组合法目标。

## 最小使用场景

声明一个便捷账号用户仅需必填属性 `EndUserId`。最小场景：一个 `String` 参数传入用户名，一个 `ALIYUN::EdsUser::User` 资源，一个输出回读 `EndUserId`。最短局部结构示例（占位符，非完整模板）：

```json
{
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "ALIYUN::EdsUser::User",
      "Properties": {
        "EndUserId": { "Ref": "<参数名>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "EndUserId"] }
    }
  }
}
```

对应参数在 `Parameters` 中声明为 `Type: "String"`，值由调用方提供，且仍须满足 `EndUserId` 的 3~24 字符、小写字母/数字/下划线约束。示例中的占位符必须替换为用户指定的实际名称，不得将示例名称当作交付内容。

## 离线校验要点

- 模板可解析为合法 JSON，`ROSTemplateFormatVersion` 为 `"2015-09-01"`；资源 `Type` 正确且显式声明 `Properties`。
- 逐项核对用户指定的逻辑 ID、参数名、输出名、`AllowedValues` 顺序、`Ref` / `Fn::GetAtt` 表达式、条件表达式与要求保留的内容；即使本页示例使用另一种有效写法，也按用户约束输出。
- `EndUserId` 存在：字面值满足 3~24 位小写字母/数字/下划线；为 `Ref` 参数时核对参数已声明且 `Type: "String"`。
- `OwnerType` 在 `AllowedValues` 内；`PasswordExpireDays` 在 30~365 内；`AutoLockTime` 格式正确；`IsLocalAdmin` 为布尔值。
- `Fn::GetAtt` 目标为已声明资源且属性合法（本摘要仅确认 `EndUserId`）；`Ref` 目标合法。
- 资源与关联输出的 `Condition` 一致；条件不满足时不引用未创建资源的属性。
- 回读交付文件确认无遗漏；离线校验仅证明模板结构与引用正确，不证明云端部署结果。

## 查询顺序与重试

1. 优先使用随任务提供的离线官方属性摘要与本知识库页面。
2. 摘要未覆盖、截断或存疑的字段，再查 ROS `GetResourceType`（资源类型 `ALIYUN::EdsUser::User`）或官方文档页确认。
3. 在线查询遇临时网络错误（如元数据暂不可用、域名解析失败）：短暂等待后重试同一调用一次；仍失败则如实报告临时失败，不得把查询失败当作属性不受支持，也不得用记忆中的字段替代未确认约束。

## 官方来源与未确认项

- `ALIYUN::EdsUser::User` 官方类型定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user
- 本页字段类型、必填性、枚举、范围与输出属性均来自上述官方来源的离线 `GetResourceType` 属性摘要。
- 未覆盖字段、被截断的描述（`Email` 条件必填规则、`PasswordExpireDays` 到期行为）与版本差异，应在需要时查询目标官方 schema 确认。
