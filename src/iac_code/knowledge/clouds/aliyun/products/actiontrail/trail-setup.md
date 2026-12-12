# 配置跟踪与启停日志

返回产品入口：[操作审计（ActionTrail）](knowledge://clouds/aliyun/products/actiontrail/actiontrail.md)。本页面向用 ROS 新建跟踪并启停日志记录的场景；接管既有跟踪与后续配置变更见[接管已有跟踪与配置变更](knowledge://clouds/aliyun/products/actiontrail/trail-migration.md)。

## 创建跟踪（ALIYUN::ACTIONTRAIL::Trail）

### 名称与事件类型

- `Name`（必填）：长度 6–36 字符。[官方帮助页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail)写“以英文字母开头，可含英文字母、数字、短划线（-）、下划线（_）”，`GetResourceType` 摘要写“以小写字母开头”，两处口径不一致；新命名保守按小写字母开头，必要时以官方 schema 核实。同一账号内名称不可重复，且不允许更新。
- `EventRW`（可选）：投递事件的读写类型，枚举 `All`/`Read`/`Write`，默认 `Write`。需要读事件时显式设 `Read` 或 `All`，不要依赖默认值。

### 投递目标（至少其一）

- `OssBucketName`：OSS 存储空间名称，长度 3–63，以小写字母或数字开头，可含小写字母、数字、短划线。桶须预先创建；同栈创建时用属性引用建立依赖。
- `OssKeyPrefix`（可选）：投递到 OSS 的对象名前缀，长度 6–32，以英文字母开头，可含英文字母、数字、短划线、正斜线（/）、下划线。
- `SlsProjectArn`：SLS Project 的 ARN。Project 与 LogStore 须预先创建，LogStore 必须命名为 `actiontrail_<跟踪名称>`。
- 两者单独看均可选，但整体至少其一；都省略即违反条件必填。

### 角色

- `RoleName`（可选）：操作审计服务关联角色名称。帮助页默认值为 `AliyunServiceRoleForActionTrail`，schema 摘要写作 `serviceroleforactiontrail`，两处不一致；依赖特定角色时先核对目标账号实际配置，不臆造默认值。
- `SlsWriteRoleArn`（可选）：操作审计向 SLS 投递事件时扮演的角色 ARN。[官方帮助页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail)对该属性未给出附加约束；`GetResourceType` 的 schema 描述含省略该参数时的行为说明，但提供的摘录恰在该处截断，省略与同账号/跨账号投递的具体角色要求**待核实**：使用前经官方文档或 ROS `GetResourceType` 查完整描述，不臆造权限配置。

输出：`Fn::GetAtt` 可取 `Name`。

## 启停日志（ALIYUN::ACTIONTRAIL::TrailLogging）

- `Enable`（必填，boolean）：`true` 启用、`false` 停用日志记录。
- `Name`（必填）：目标跟踪名称，长度 6–36，命名口径同上；必须指向已存在的跟踪。本资源不创建跟踪；跟踪在模板外时其存在性无法离线校验，须先确认，不臆造跟踪已存在。
- 输出：`IsLogging`、`LatestDeliveryError`、`LatestDeliveryTime`、`StartLoggingTime`、`StopLoggingTime`（精确语义以[官方文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-traillogging)为准），可用于核对投递是否成功。
- 依赖顺序：同栈用 `Fn::GetAtt` 取 `Trail` 的 `Name`，引用本身建立隐式依赖（跟踪先于启用日志创建）；两资源共享同一名称参数时用资源级 `DependsOn` 保证跟踪先就绪；栈外跟踪经已声明参数 `Ref` 传入并确保先就绪。

最小局部片段（仅示意依赖写法，非完整模板）：

```json
"AuditTrailLogging": {
  "Type": "ALIYUN::ACTIONTRAIL::TrailLogging",
  "Properties": {
    "Name": {"Fn::GetAtt": ["AuditTrail", "Name"]},
    "Enable": true
  }
}
```

## 引用规则与配置取舍

- `Ref` 合法目标：已声明资源、已声明参数、支持的 ROS 伪参数（如 `ALIYUN::StackId`）。`Fn::GetAtt` 合法目标：仅限已声明资源的合法输出属性（如 `["<TrailLogicalId>", "Name"]`）。两者目标集合不同，不得混用，不能对参数或伪参数取属性。
- 仅填写必填、条件必填与实际需要的属性；依赖服务默认值前先核对官方文档的默认值口径（如上文 `RoleName` 的口径差异），不凭记忆推断缺失细节。

## 静态核对与易错点

- 必填：`Trail.Name`；`TrailLogging.Enable`、`TrailLogging.Name`。`EventRW` 取值限于 `All`/`Read`/`Write`。
- `OssBucketName`/`SlsProjectArn` 至少其一（可静态检查）。
- 逐项核对 `Ref`/`Fn::GetAtt`：目标已声明、所取属性在该资源合法输出列表内（`Trail` 仅 `Name`；`TrailLogging` 见上文输出）。
- 易错：两个投递目标都省略；对参数/伪参数取 `Fn::GetAtt`；`TrailLogging.Name` 与既有跟踪名不一致或跟踪未就绪；SLS 投递漏建 `actiontrail_<跟踪名称>` LogStore 或投递角色权限不足。
- 以上均为离线校验；目标存在性、角色权限、部署与运行时结果不宣称已验证。

## 官方来源

- `ALIYUN::ACTIONTRAIL::Trail`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail
- `ALIYUN::ACTIONTRAIL::TrailLogging`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-traillogging
