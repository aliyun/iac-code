# 媒资分类的配置迁移与既有分类保护

本专题属于产品入口[智能媒体服务（ICE）ROS 资源参考](knowledge://clouds/aliyun/products/ice/ice.md)，适用于把既有媒资分类体系纳入 ROS 栈管理，或在栈内迭代 `ALIYUN::ICE::Category` 配置（改名、改挂父分类、切换类型）时的迁移决策。媒资挂接细节见[媒资注册与分类挂接](knowledge://clouds/aliyun/products/ice/mediainfo-register.md)。只在栈内新建分类、不改动既有分类时，产品入口已给出选型、必填属性与返回属性，无需阅读本专题。结论仅支撑模板生成与离线校验；未经官方资料核实的云端行为在文中明确标注，不得断言。

## 何时采用

- 栈内新建分类：声明 `ALIYUN::ICE::Category`，由栈负责创建与后续配置。
- 复用既有分类：下游直接引用既有 `CateId`；既有分类 ID 可在 IMS 控制台「媒资管理 > 分类管理」查看，或经 [GetCategories](https://help.aliyun.com/zh/ims/developer-reference/api-ice-2020-11-09-getcategories) 查询分类及其子分类。
- 既有分类纳管或配置变更：按下方更新边界与决策顺序选择变更路径，先保护、后变更，避免破坏既有分类 ID 与其下媒资的挂接引用。

## 创建分类时先定下来的事

- `CateName`（string，必填）：分类名称，最长 64 字节，UTF-8 编码；字节数不等于字符数，中文名称按字节核算。
- `ParentId`（integer，可选）：指向已存在的父分类；同栈写 `{"Fn::GetAtt": ["<父分类逻辑ID>", "CateId"]}`，复用既有分类时填其 `CateId` 数值，不要传分类名称或字符串。
- `Type`（string，可选）：`default`（默认值，音视频/图片分类）或 `material`（短视频素材分类），按要挂接的媒资形态选择；仅在业务需要 `material` 或调用方明确指定时显式写入。官方 schema 对该属性给出 `AllowedValues`：`default`、`material`，需要取值限制时以此为准。
- 返回属性集合见产品入口。`Level` 表示分类层级：官方示例把该输出描述为 0、1、2 依次对应一级、二级、三级分类，可据此核对新建分类落在哪一层；示例只展示到三级，更深层级是否支持未在资源文档说明，需要更深层级时先查 IMS 分类管理文档或 `GetResourceType`，不据示例断言层级上限。
- 下游依赖先盘点：`ALIYUN::ICE::MediaInfo` 的 `CateId`、模板内其他 `Fn::GetAtt` 引用、写死的分类 ID 以及业务系统存储的分类 ID 都可能指向本分类；任何导致分类替换的变更都会波及这些引用。
- 来源：[ALIYUN::ICE::Category 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-category)。

## 三个属性的更新边界（官方文档已核实）

- `CateName`：允许更新。改名属原地变更，ROS 直接修改保留原资源、物理 ID 不变，因此 `CateId` 不变，按 `CateId` 挂接的媒资引用不受影响。IMS API 侧印证：[UpdateCategory](https://help.aliyun.com/zh/ims/developer-reference/api-ice-2020-11-09-updatecategory) 请求参数仅 `CateId` 与 `CateName`，只支持按分类 ID 定位并更新名称。
- `ParentId`：不允许更新。改挂父分类不是原地变更。
- `Type`：不允许更新。在 `default` 与 `material` 之间切换同样不是原地变更。
- 「直接修改（物理 ID 不变）」与「替换更新（删除后重建、物理 ID 变化）」的区分见官方[替换更新文档](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)。

## 保护既有分类的决策顺序

1. 仅改名：原地更新 `CateName`，保留逻辑 ID 与全部 `CateId` 引用；不要为此走替换或新建路径，避免无谓引入分类 ID 变化。
2. 需改 `ParentId` 或 `Type`：先核实再动手。核实入口是官方资源文档的允许更新列、ROS `GetResourceType` 的属性 schema，以及用更改集（`ChangeSetType` 取 `UPDATE`）预览本次更新是否会删除或替换分类；更改集执行成功后更新才真正生效，执行前可检查和修改模板（[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)）。不要凭「不允许更新」就断言 ROS 一定会替换、一定报错或必须人工删除。
3. 若核实为替换：ROS 替换更新需在更新资源栈时显式启用，行为是删除资源后重新创建、物理 ID 变化（通用语义见官方[替换更新文档](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)）。对分类即得到新的 `CateId`：模板内引用旧 `CateId` 的输出与资源、栈外系统记录的分类 ID、挂在旧分类下的媒资都需逐项列出并准备重新指向。本资源是否支持替换更新、替换后旧分类与旧挂接如何处置未经核实，不得默认采用。
4. 按对既有对象影响从小到大选择保护路径：
   - 新建目标分类并迁移挂接（优先评估）：用新的 `CateName`/`ParentId`/`Type` 声明新分类资源（新逻辑 ID），创建后取得新 `CateId`。`MediaInfo` 的 `CateId` 允许更新（官方属性表标注「是」），栈内媒资可经栈更新把 `CateId` 改指新分类；栈外既有媒资经 IMS 媒资管理接口或控制台调整分类，接口参数以官方文档为准，既有媒资的当前分类可经 [GetMediaInfo](https://help.aliyun.com/zh/ims/developer-reference/api-ice-2020-11-09-getmediainfo) 返回的 `CateId` 盘点。迁移完成前保留旧分类，避免其下媒资失去归属；确认业务切换完成后再决定旧分类是否下线。
   - 让旧分类退出栈管理但保留云端对象：先把该资源的 `DeletionPolicy` 改为 `Retain` 并更新资源栈，再从模板的 `Resources` 与相关 `Outputs` 中移除它并再次更新（[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)）。`Retain` 表示仅从栈移除、保留资源本身；`Delete` 则删除资源本身（[Resources 文档](https://help.aliyun.com/zh/ros/user-guide/resources)）。退出后旧分类不再受该栈管理，后续变更与清理需另行负责。
   - 既有分类纳入栈管理：评估[将现有资源导入资源栈](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)，经更改集且 `ChangeSetType` 取 `IMPORT`，`ResourcesToImport` 提供 `LogicalResourceId`、`ResourceType` 与 JSON 字符串形式的 `ResourceIdentifier`；模板中待导入资源必须包含 `DeletionPolicy`，否则导入不成功（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)）。Category 的标识符键名用 GetTemplateSummary 核对，导入支持范围以官方文档为准。未核实导入可行性前可不导入：把既有分类 ID 作为参数传入媒资的 `CateId` 或新分类的 `ParentId` 直接引用，栈只管理新增部分。
5. 迁移后回读：分类输出仍只取产品入口所列的返回属性，用 `ParentId`、`Level` 核对新分类的父级与层级是否落在预期位置；媒资侧要改的是 `CateId` 引用，不是 `MediaId`。

## 必须先核实、不得断言

- 改 `ParentId`/`Type` 时 ROS 对 `ALIYUN::ICE::Category` 的实际处理方式（直接失败、替换、还是需启用替换更新）：官方资源文档只给出「不允许更新」，具体行为以官方 schema 与更改集预览为准。
- 替换后旧分类下媒资的归属：是否自动迁移、是否留在旧分类、非空分类能否删除，以及 `Type` 切换对已挂接媒资可用性的影响，均未经核实。
- `DeletionPolicy` 只影响从栈移除或删除资源栈时是否保留资源本身，不是「更新时不会被替换」的保证；`Retain` 在替换场景的具体行为以官方文档与更改集预览为准。官方 Resources 页未列出 `UpdateReplacePolicy`，不要照搬其他编排引擎的同名属性。
- 资源导入对 `ALIYUN::ICE::Category` 的支持情况与标识符键名。
- 以上路径的云端执行结果、权限与配额均未验证；离线校验通过不代表云端更新或迁移已执行、成功。

## 易错边界与排查

- 把改名当成不可更新而走替换路径：`CateName` 允许更新，应原地改名；替换会无谓引入 `CateId` 变化风险。
- 把 `ParentId`、`Type` 当普通可更新属性直接改：两者不允许更新，先核实再选迁移路径。
- 输入与输出属性集合、`Ref` 与 `Fn::GetAtt` 的合法目标以产品入口为唯一出处，本专题不重复；迁移只改分类配置与媒资的 `CateId` 挂接，不改 `MediaId`。`ParentId` 与媒资的 `CateId` 只取分类的 `CateId`（integer），不是 `MediaId` 或分类名称，也不要用输入参数替代分类返回值。

## 最短局部片段

同栈父子分类的引用写法（置于 `Resources` 下，占位符替换为调用方指定的名称）：

```json
"<ChildCategoryLogicalId>": {
  "Type": "ALIYUN::ICE::Category",
  "Properties": {
    "CateName": { "Ref": "<CateNameParam>" },
    "ParentId": { "Fn::GetAtt": ["<ParentCategoryLogicalId>", "CateId"] }
  }
}
```

保护既有分类时，只在该资源定义上增加一行 `"DeletionPolicy": "Retain"`（与 `Type`、`Properties` 同级），不必粘贴整份模板。片段仅说明结构与离线校验，不代表云端执行结果。

## 官方来源

- `ALIYUN::ICE::Category`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-category
- UpdateCategory（仅支持改名）：https://help.aliyun.com/zh/ims/developer-reference/api-ice-2020-11-09-updatecategory
- GetCategories：https://help.aliyun.com/zh/ims/developer-reference/api-ice-2020-11-09-getcategories
- GetMediaInfo：https://help.aliyun.com/zh/ims/developer-reference/api-ice-2020-11-09-getmediainfo
- ROS Resources（DeletionPolicy）：https://help.aliyun.com/zh/ros/user-guide/resources
- 替换更新（物理 ID 变化、需显式启用）：https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource
- 使用更改集更新资源栈：https://help.aliyun.com/zh/ros/user-guide/create-a-change-set
- CreateChangeSet（IMPORT 与 ResourcesToImport）：https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset
- 从资源栈中移除资源：https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack
- 将现有资源导入资源栈：https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack
- GetResourceType：https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype
