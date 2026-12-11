# 创建与复用云SSO 用户组

本页对应 `ALIYUN::CloudSSO::Group`，字段完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-group)。

## 何时采用

- 需要按职能、项目或权限边界把人员分组，再统一分发访问权限：在已存在的云SSO 目录内创建用户组，作为后续权限授予的对象。
- 用户组已由控制台、其他栈或企业流程创建：复用既有组，把组标识作为参数传给需要它的对象，不要在模板里重复声明同名组。离线依据只覆盖创建型资源，读取已有组的方式需查 ROS `GetResourceType` 元数据与官方资源目录。
- 组只是临时环境的配套对象、需要随栈回收：同栈新建更合适；长期治理用的组优先复用。

## 依赖与命名约束

- 已存在的云SSO 目录：`DirectoryId` 必填，资源不创建目录；与同目录内的 `ALIYUN::CloudSSO::User` 引用同一目录来源。目录来源选择与 ID 层级辨析见[规划目录与身份来源及条件部署](knowledge://clouds/aliyun/products/cloudsso/plan-directory-and-conditional-deployment.md)。
- `GroupName` 必填，官方资源定义给出 `AllowedPattern` 为 `^[a-zA-Z0-9._-]{1,128}$`：可含字母、数字、下划线（_）、连字符（-）、句点（.），最长 128 字符，不接受 `@`；超出字符集或长度会在模板校验或创建阶段失败。与用户名的校验不同：`UserName` 额外允许 `@`、上限 64 字符（见[开通与维护云SSO 用户](knowledge://clouds/aliyun/products/cloudsso/user-management.md)），两套正则不得混用。
- `Description` 可选，最长 1024 字符（`Length.Max: 1024`），只在需要说明组的用途时写入。
- 资源属性为平铺字段，无嵌套配置对象；资源标识输出为 `GroupId`，通过 `Fn::GetAtt` 从已声明的组资源获取。

最短局部片段（`Resources` 内，非完整模板；`<...>` 为占位符，生成时替换为实际指定的逻辑 ID 与参数名，仅列必填属性）：

```json
"<GroupLogicalId>": {
  "Type": "ALIYUN::CloudSSO::Group",
  "Properties": {
    "DirectoryId": {"Ref": "<DirectoryIdParameter>"},
    "GroupName": {"Ref": "<GroupNameParameter>"}
  }
}
```

输出组标识使用 `{"Fn::GetAtt": ["<GroupLogicalId>", "GroupId"]}`。

## 操作决策

- 组名要迁移或规范化时，先确认更新行为：离线依据未说明 `GroupName` 是否允许更新、是否触发资源替换，变更前查官方资源定义的更新类型，不要假设改名一定原地生效。
- 组名唯一性不是已核实约束：离线依据只给出字符集与长度，未说明唯一性范围；需要按名去重或复用判断时查官方资源定义与云SSO 目录现状，不要假设重复创建同名组一定成功或一定失败。
- 其他部署模式的条件必选项以官方资源定义为准，不据本页片段推断。

## 易错边界

- 用邮箱风格命名用户组：`GroupName` 的字符集不含 `@`，套用 `UserName` 的规则会校验失败。
- 把截断的描述摘录当完整约束：本页正则与长度来自 schema 约束项，其余未列出的限制以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-group)为准。
