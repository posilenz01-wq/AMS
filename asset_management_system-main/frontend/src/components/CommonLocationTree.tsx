import { Box, Collapse, IconButton, Typography } from '@mui/material'
import { ExpandMore, ExpandLess } from '@mui/icons-material'
import { useState } from 'react'

export interface LocationNode {
  id: string
  name: string
  type: string
  children?: LocationNode[]
}

interface CommonLocationTreeProps {
  node: LocationNode
  level?: number
  defaultExpanded?: boolean
}

const CommonLocationTree: React.FC<CommonLocationTreeProps> = ({
  node,
  level = 0,
  defaultExpanded = false,
}) => {
  const hasChildren = !!node.children?.length
  const [open, setOpen] = useState(defaultExpanded && level === 0)

  return (
    <Box sx={{ pl: level * 2 }}>
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          cursor: hasChildren ? 'pointer' : 'default',
        }}
        onClick={() => hasChildren && setOpen(!open)}
      >
        {hasChildren && (
          <IconButton size="small">
            {open ? <ExpandLess /> : <ExpandMore />}
          </IconButton>
        )}

        <Typography
          variant="body2"
          sx={{
            fontWeight: level === 0 ? 600 : 400,
            ml: hasChildren ? 0 : 4,
          }}
        >
          {node.name} ({node.type})
        </Typography>
      </Box>

      {hasChildren && (
        <Collapse in={open} timeout="auto" unmountOnExit>
          {node.children!.map((child) => (
            <CommonLocationTree
              key={child.id}
              node={child}
              level={level + 1}
              defaultExpanded={defaultExpanded}
            />
          ))}
        </Collapse>
      )}
    </Box>
  )
}

export default CommonLocationTree
