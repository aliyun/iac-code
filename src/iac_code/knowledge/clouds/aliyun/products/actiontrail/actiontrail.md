# 操作审计（ActionTrail）ROS 资源参考

本页位于 `knowledge://clouds/aliyun/products/actiontrail/actiontrail.md`，适用于阿里云操作审计（ActionTrail）原生 ROS 模板的生成与离线校验，覆盖 `ALIYUN::ACTIONTRAIL::Trail`（创建跟踪）与 `ALIYUN::ACTIONTRAIL::TrailLogging`（启用/停用跟踪日志记录）。属性名、必填项、枚举与取值范围以官方 ROS 资源文档及 `GetResourceType` 属性摘要核实为准（来源见文末）；离线摘要中被截断的约束已逐一注明，使用前应查询官方 schema，不臆造属性名、取值或产品范围。本页仅支撑模板生成与离线 JSON/结构校验，不代表云端库存、权限、部署或运行时健康已验证。

## 导航与查询顺序

- 产品知识与专题导航：[knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 原生模板最佳实践（函数、条件部署、Outputs）：[knowledge://clouds/aliyun/products/ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（AssociationProperty、Label、分组）：[knowledge://clouds/aliyun/products/ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)

查询顺序：先读本页与 `ros-template.md`，确定资源类型、必填项与引用关系，再按需核实官方 schema。

- 不确定的属性/Schema → `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`（以当前环境实际提供的工具为准）或 `aliyun_api_doc`（product=ROS、action=GetResourceType）。
- 不熟悉的资源类型/属性 → `aliyun_doc_search`（ROS 传 `category_id=28850`）；摘要不足 → `web_fetch` 官方文档。
- 临时失败处理：`GetResourceType` 元数据提示“暂时不可用”时，短暂等待后原样重试一次；仍失败则报告临时故障，不要据此判定该 API 不受支持。在线文档搜索出现域名解析失败等网络问题时，不要反复重试同一在线搜索，改用离线官方知识与 schema，并在结果中标注未确认项；不得凭记忆臆造字段。

## 资源关系与前置依赖

| 资源类型 | 用途 | 必填属性 | 可用输出属性（`Fn::GetAtt`） |
| --- | --- | --- | --- |
| `ALIYUN::ACTIONTRAIL::Trail` | 创建审计跟踪，定义事件读写类型与投递目标（OSS 存储空间或日志服务 SLS Project） | `Name` | `Name` |
| `ALIYUN::ACTIONTRAIL::TrailLogging` | 对已存在的跟踪启用或停用日志记录，本身不创建跟踪 | `Enable`、`Name` | `IsLogging`、`LatestDeliveryError`、`LatestDeliveryTime`、`StartLoggingTime`、`StopLoggingTime` |

- `TrailLogging.Name` 必须指向已存在的跟踪，其值须与目标跟踪名称一致：同一模板内用 `Fn::GetAtt` 取 `Trail` 的输出属性 `Name`，建立隐式依赖（跟踪先于启用日志创建）；跟踪在模板之外时，经已声明参数传入其名称（`Ref` 参数）并确保跟踪先就绪。
- `TrailLogging` 不要求同模板必须声明 `Trail`，可单独用于启停云端已有跟踪；此时跟踪存在性无法离线校验，应向用户确认，不臆造跟踪已存在的结论。
- 提前准备投递目标。OSS 投递需要可写入的存储空间。SLS 投递需要目标 Project 及同一 Project 下名为 `actiontrail_<跟踪名称>` 的 Logstore，并核对投递角色权限。同栈声明目标时，可通过属性引用建立依赖。
- 上述引用关系与“至少其一”约束可在模板结构层面核对；目标是否真实存在、角色是否具备写入权限属运行时前提，本页不宣称已验证。

## ALIYUN::ACTIONTRAIL::Trail 关键属性

用途：创建操作审计跟踪，将操作事件投递到 OSS 或日志服务（SLS）。以下属性均直接位于该资源的 `Properties` 下，为标量字段，无嵌套配置对象或列表项。

| 属性 | 类型 | 必填 | 约束/说明 |
| --- | --- | --- | --- |
| `Name` | string | 必填 | 跟踪名称。长度 6–36 字符，以小写字母开头，可含小写字母、数字、短划线（`-`）和下划线（`_`）。跟踪名称在同一账号下须唯一。 |
| `EventRW` | string | 可选 | 投递事件的读写类型。枚举 `AllowedValues`：`All`、`Read`、`Write`；默认 `Write`。 |
| `OssBucketName` | string | 可选（条件必填） | 投递目标 OSS 存储空间名称。长度 3–63 字符，以小写字母或数字开头，可含小写字母、数字和短划线（`-`）。与 `SlsProjectArn` 至少指定其一。 |
| `OssKeyPrefix` | string | 可选 | 投递到 OSS 的对象名前缀。长度 6–32 字符，以英文字母开头，可含英文字母、数字、短划线（`-`）、正斜线（`/`）和下划线（`_`）。 |
| `RoleName` | string | 可选 | 操作审计关联角色名称。官方帮助页与 schema 描述使用不同的默认角色名。依赖特定角色时，先核对目标账号中的实际配置。 |
| `SlsProjectArn` | string | 可选（条件必填） | 投递目标日志服务（SLS）Project 的 ARN。与 `OssBucketName` 至少指定其一。 |
| `SlsWriteRoleArn` | string | 可选 | 操作审计向 SLS 投递时扮演的角色 ARN。省略时操作审计通过服务关联角色创建所需资源。显式指定时，同账号投递要配置对应的服务关联角色权限，跨账号投递要绑定投递所需的系统权限策略。 |

条件必填规则（官方约束，来源见文末）：`OssBucketName` 与 `SlsProjectArn` 至少指定其一。两者单独看均为可选，但投递目标整体不可缺省。

可用输出属性（`Fn::GetAtt`）：`Name`。

本页未列出的其他属性或能力，其属性名、必填项与取值范围以官方 `GetResourceType` schema 为准，未确认前不要写入。

## ALIYUN::ACTIONTRAIL::TrailLogging 关键属性

用途：对已存在的跟踪开启或停止日志记录。以下属性均直接位于该资源的 `Properties` 下。

| 属性 | 类型 | 必填 | 约束/说明 |
| --- | --- | --- | --- |
| `Enable` | boolean | 必填 | `true` 启用跟踪日志记录，`false` 停止记录。 |
| `Name` | string | 必填 | 已存在的目标跟踪名称。长度 6–36 字符，以小写字母开头，可含小写字母、数字、短划线（`-`）和下划线（`_`）。 |

可用输出属性（`Fn::GetAtt`）：`IsLogging`、`LatestDeliveryError`、`LatestDeliveryTime`、`StartLoggingTime`、`StopLoggingTime`（精确类型与语义以官方文档为准）。

同栈让两个资源共享同一个名称参数时，使用资源级 `DependsOn` 保证跟踪先就绪。通过 `Fn::GetAtt` 引用跟踪的 `Name` 时，引用本身已建立依赖。

## 引用与命名规则（通用）

- 命名保留：用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的命名及未授权改动的内容必须保留。
- `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数（如 `ALIYUN::StackId`）。
- `Fn::GetAtt` 的合法目标：仅限已声明资源的合法输出属性（见上文各资源输出列表，如 `["<TrailLogicalId>", "Name"]`）；不能把参数或伪参数当作被取属性的资源。两个运算符的合法目标集合不同，不得合并为同一组规则。
- 仅按需填写用户要求、必填及条件必填的属性。用户明确要求的取值应写入对应属性，包括与服务默认值相同的取值。
- 任务约束优先：当任务明确限定资源、属性或输出集合时，按任务约束逐字生成，不为满足 schema 必填/条件必填项而添加未授权属性。对任务未覆盖的必填/条件必填约束（如 `Trail` 投递目标“至少其一”），须在交付说明中明确指出该偏差及其运行时影响，不静默省略，也不宣称已满足完整 schema；此优先规则不改变产品自身的必填约束。
- 未确认字段：任务必需但本页未确认的字段，应查询目标资源的官方 schema（官方资源文档或 `GetResourceType`）；无法确认时在交付中明确说明，不臆造。
- 不得凭字段名或 API/SDK 参数推断 ROS 属性层级；本页两个资源的属性均直接位于 `Properties` 下。
- 适用范围：本页资源类型约束仅适用于涉及的 ActionTrail 资源，不据此删除模板中既有的非目标资源。

## 典型场景：创建跟踪并启用日志记录

下例创建跟踪，将事件投递到调用方指定的已有 OSS 存储空间，并启用日志记录。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "TrailName": {
      "Type": "String",
      "MinLength": 6,
      "MaxLength": 36,
      "AllowedPattern": "^[a-z][a-z0-9_-]{5,35}$",
      "Label": {"en": "Trail name", "zh-cn": "跟踪名称"}
    },
    "ExistingBucketName": {
      "Type": "String",
      "Label": {"en": "Existing bucket", "zh-cn": "已有存储空间"}
    }
  },
  "Resources": {
    "AuditTrail": {
      "Type": "ALIYUN::ACTIONTRAIL::Trail",
      "Properties": {
        "Name": {"Ref": "TrailName"},
        "OssBucketName": {"Ref": "ExistingBucketName"}
      }
    },
    "AuditTrailLogging": {
      "Type": "ALIYUN::ACTIONTRAIL::TrailLogging",
      "Properties": {
        "Name": {"Fn::GetAtt": ["AuditTrail", "Name"]},
        "Enable": true
      }
    }
  },
  "Outputs": {
    "TrailName": {"Label": "跟踪名称", "Value": {"Fn::GetAtt": ["AuditTrail", "Name"]}},
    "LoggingState": {"Label": "日志记录状态", "Value": {"Fn::GetAtt": ["AuditTrailLogging", "IsLogging"]}}
  }
}
```

- `TrailLogging.Name` 经 `Fn::GetAtt` 取同一模板内 `Trail` 的 `Name` 输出，建立隐式依赖；跟踪在模板之外时经已声明参数传入其名称并确保先就绪。
- `OssBucketName` 满足“与 `SlsProjectArn` 至少其一”的条件必填，也可改用 `SlsProjectArn`；投递目标须先存在并就绪。
- 仅写入必填/条件必填/用户要求的属性；`EventRW`、`RoleName`、`OssKeyPrefix`、`SlsWriteRoleArn` 等可选属性按启用条件按需添加，不主动补默认值。

## 必要校验与易错点

- 离线校验清单：
  - 模板为合法 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`，资源 `Type` 拼写正确。
  - 必填项：`Trail.Name`、`TrailLogging.Enable`、`TrailLogging.Name`；属性名、枚举与取值范围与官方 schema 一致，`EventRW` 取值限于 `All`/`Read`/`Write`。
  - `Trail` 的 `OssBucketName` 与 `SlsProjectArn` 至少其一（可静态检查）；任务明确限定属性集合而无法满足时，在交付说明中报告偏差，不添加未授权属性。
  - 逐项核对 `Ref` / `Fn::GetAtt` 目标：资源与参数已声明、所取属性在该资源合法输出列表内、逻辑 ID 与用户指定逐字一致。
  - `TrailLogging.Name` 指向已存在或同模板先行创建的跟踪。
  - 使用 `Conditions` 时，`Fn::Equals` 等表达式引用的参数须已声明。
- 易错点：
  - 把 `OssBucketName`/`SlsProjectArn` 当作纯可选而两者都省略，违反至少其一的条件必填。
  - 用 `Fn::GetAtt` 取参数或伪参数的属性，或把 `Ref` 与 `Fn::GetAtt` 的合法目标混同。
  - 对用户指定的逻辑 ID 改名、加后缀或以示例名替代。
  - `TrailLogging.Name` 与已存在跟踪名称不一致，或跟踪尚未创建。
  - 使用 SLS 投递时，核对目标 Project、Logstore 名称及投递角色权限。
- 以上均为离线校验，不宣称库存、权限、部署或运行时结果已验证。

## 官方来源

- `ALIYUN::ACTIONTRAIL::Trail`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail#concept-266635
- `ALIYUN::ACTIONTRAIL::TrailLogging`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-traillogging#concept-266645
- 属性类型、命名规则和角色语义见 ROS `GetResourceType`。SLS 投递前置条件见上方 `Trail` 官方文档。
